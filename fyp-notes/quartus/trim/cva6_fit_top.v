// Fit/timing check only: the core with its memory bus and interrupts brought out as virtual pins.
// Debug probes (rvfi) are left open and the coprocessor interface is tied off.
module cva6_fit_top (
	input  wire         clk_i,
	input  wire         rst_ni,
	input  wire [1:0]   irq_i,
	input  wire         ipi_i,
	input  wire         time_irq_i,
	input  wire         debug_req_i,
	output wire [469:0] noc_req_o,
	input  wire [209:0] noc_resp_i
);
	cva6 i_cva6 (
		.clk_i(clk_i),
		.rst_ni(rst_ni),
		.boot_addr_i(64'h0000000080000000),
		.hart_id_i(64'd0),
		.irq_i(irq_i),
		.ipi_i(ipi_i),
		.time_irq_i(time_irq_i),
		.debug_req_i(debug_req_i),
		.rvfi_probes_o(),
		.cvxif_req_o(),
		.cvxif_resp_i(178'd0),
		.noc_req_o(noc_req_o),
		.noc_resp_i(noc_resp_i)
	);
endmodule
