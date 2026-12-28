module tb_top (
  input  wire         clk_i,
  input  wire         rst_ni,
  output wire [469:0] noc_req_o,
  input  wire [209:0] noc_resp_i
);
  cva6 i_cva6 (
    .clk_i(clk_i), .rst_ni(rst_ni),
    .boot_addr_i(64'h0000000080000000), .hart_id_i(64'd0),
    .irq_i(2'b00), .ipi_i(1'b0), .time_irq_i(1'b0), .debug_req_i(1'b0),
    .rvfi_probes_o(), .cvxif_req_o(), .cvxif_resp_i('0),
    .noc_req_o(noc_req_o), .noc_resp_i(noc_resp_i)
  );
endmodule
