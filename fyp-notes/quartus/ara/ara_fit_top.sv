// Fit check only: Ara alone (no CVA6, no SoC), types copied from ara_soc.sv; ports are virtual pins.
`include "axi/typedef.svh"
`include "ara/intf_typedef.svh"
module ara_fit_top import axi_pkg::*; import ara_pkg::*; #(
  parameter int unsigned NrLanes = 2,
  parameter int unsigned VLEN    = 256,
  localparam int unsigned AxiAddrWidth = 64, localparam int unsigned AxiDataWidth = 64*NrLanes/2,
  localparam int unsigned AxiIdWidth = 5, localparam int unsigned AxiUserWidth = 1
) (
  input  logic clk_i, input logic rst_ni,
  input  logic [511:0] acc_req_i,
  output logic [511:0] acc_resp_o,
  output logic [511:0] axi_req_o,
  input  logic [255:0] axi_resp_i
);
  localparam logic [63:0] DRAMBase = 64'h8000_0000, DRAMLength = 64'h40000000, UARTBase = 64'hC000_0000, UARTLength = 64'h1000,
                          CTRLBase = 64'hD000_0000, CTRLLength = 64'h1000;
  localparam AxiNarrowDataWidth = 64;
  localparam fpu_support_e FPUSupport = FPUSupportHalfSingleDouble;
  typedef logic [AxiAddrWidth-1:0] addr_t;
  typedef logic [AxiDataWidth-1:0] data_t;
  typedef logic [AxiDataWidth/8-1:0] strb_t;
  typedef logic [AxiIdWidth-2:0] id_t;
  typedef logic [AxiUserWidth-1:0] user_t;
  `AXI_TYPEDEF_ALL(ara_axi, addr_t, id_t, data_t, strb_t, user_t)
  // Modify configuration parameters
  function automatic config_pkg::cva6_user_cfg_t gen_usr_cva6_config(config_pkg::cva6_user_cfg_t cfg);
    cfg.AxiAddrWidth          = AxiAddrWidth;
    cfg.AxiDataWidth          = AxiNarrowDataWidth;
    cfg.AxiIdWidth            = AxiIdWidth;
    cfg.AxiUserWidth          = AxiUserWidth;
    cfg.XF16                  = FPUSupport[3];
    cfg.RVF                   = FPUSupport[4];
    cfg.RVD                   = FPUSupport[5];
    cfg.XF16ALT               = FPUSupport[2];
    cfg.XF8                   = FPUSupport[1];
//  cfg.XF8ALT                = FPUSupport[0]; // Not supported by OpenHW Group's CVFPU
    cfg.NrPMPEntries          = 0;
    // idempotent region
    cfg.NrNonIdempotentRules  = 2;
    cfg.NonIdempotentAddrBase = {UARTBase, CTRLBase};
    cfg.NonIdempotentLength   = {UARTLength, CTRLLength};
    cfg.NrExecuteRegionRules  = 3;
    //                          DRAM;       Boot ROM;   Debug Module
    cfg.ExecuteRegionAddrBase = {DRAMBase,   64'h1_0000, 64'h0};
    cfg.ExecuteRegionLength   = {DRAMLength, 64'h10000,  64'h1000};
    // cached region
    cfg.NrCachedRegionRules   = 1;
    cfg.CachedRegionAddrBase  = {DRAMBase};
    cfg.CachedRegionLength    = {DRAMLength};
    // Return modified config
    return cfg;
  endfunction

  // Generate the user defined package, starting from the template one for RVV
  localparam config_pkg::cva6_user_cfg_t CVA6AraConfig_user = gen_usr_cva6_config(cva6_config_pkg::cva6_cfg);
  // Build the package
  localparam config_pkg::cva6_cfg_t CVA6AraConfig = build_config_pkg::build_config(CVA6AraConfig_user);

  // Define the exception type
  `CVA6_TYPEDEF_EXCEPTION(exception_t, CVA6AraConfig);

  // Standard interface
  `CVA6_INTF_TYPEDEF_ACC_REQ(accelerator_req_t, CVA6AraConfig, fpnew_pkg::roundmode_e);
  `CVA6_INTF_TYPEDEF_ACC_RESP(accelerator_resp_t, CVA6AraConfig, exception_t);
  // MMU interface
  `CVA6_INTF_TYPEDEF_MMU_REQ(acc_mmu_req_t, CVA6AraConfig);
  `CVA6_INTF_TYPEDEF_MMU_RESP(acc_mmu_resp_t, CVA6AraConfig, exception_t);
  // Accelerator - CVA6's top-level interface
  `CVA6_INTF_TYPEDEF_CVA6_TO_ACC(cva6_to_acc_t, accelerator_req_t, acc_mmu_resp_t);
  `CVA6_INTF_TYPEDEF_ACC_TO_CVA6(acc_to_cva6_t, accelerator_resp_t, acc_mmu_req_t);


  cva6_to_acc_t acc_req; acc_to_cva6_t acc_resp; ara_axi_req_t axi_req; ara_axi_resp_t axi_resp;
  assign acc_req = acc_req_i[$bits(cva6_to_acc_t)-1:0];
  assign axi_resp = axi_resp_i[$bits(ara_axi_resp_t)-1:0];
  assign acc_resp_o = 512'(acc_resp);
  assign axi_req_o = 512'(axi_req);
  ara #(
    .NrLanes(NrLanes), .VLEN(VLEN), .OSSupport(1'b1), .FPUSupport(FPUSupport), .FPExtSupport(FPExtSupportEnable),
    .FixPtSupport(FixedPointEnable), .SegSupport(SegSupportEnable), .CVA6Cfg(CVA6AraConfig), .exception_t(exception_t),
    .accelerator_req_t(accelerator_req_t), .accelerator_resp_t(accelerator_resp_t), .acc_mmu_req_t(acc_mmu_req_t),
    .acc_mmu_resp_t(acc_mmu_resp_t), .cva6_to_acc_t(cva6_to_acc_t), .acc_to_cva6_t(acc_to_cva6_t),
    .AxiDataWidth(AxiDataWidth), .AxiAddrWidth(AxiAddrWidth), .axi_ar_t(ara_axi_ar_chan_t), .axi_r_t(ara_axi_r_chan_t),
    .axi_aw_t(ara_axi_aw_chan_t), .axi_w_t(ara_axi_w_chan_t), .axi_b_t(ara_axi_b_chan_t),
    .axi_req_t(ara_axi_req_t), .axi_resp_t(ara_axi_resp_t)
  ) i_ara (
    .clk_i, .rst_ni, .scan_enable_i(1'b0), .scan_data_i(1'b0), .scan_data_o(),
    .acc_req_i(acc_req), .acc_resp_o(acc_resp), .axi_req_o(axi_req), .axi_resp_i(axi_resp)
  );
endmodule
