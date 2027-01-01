for(genvar q=0;q<N*N;q=q+1) begin: order_check
 always @* if(idx==q) assert(raw==sums[q]);
end
