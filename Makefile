.PHONY: check hashes directed formal replay map
check: hashes directed formal
hashes:
	sha256sum -c SHA256SUMS
directed:
	bash directed.sh
formal:
	bash induction.sh
	bash formal.sh
replay:
	bash replay.sh
map: hashes
	mkdir -p build
	cp -r src/. build/
	ln -sfn "$(CURDIR)/deps" build/deps
	cd build && bash map.sh

.PHONY: matrix uvm
matrix: hashes
	bash formal.sh arithmetic
	bash induction.sh
	bash dv/matrix.sh protocol select mesh fresh
	bash dv/cover.sh

uvm: hashes
	@for n in 4 8; do \
	  PATH="$(CURDIR)/deps/verilator/bin:$$PATH" $(MAKE) -f dv/uvm.mk N=$$n || exit 1; \
	done

.PHONY: compose
compose: hashes
	bash dv/compose.sh
