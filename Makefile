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

.PHONY: axis
axis: hashes
	bash axis/test.sh

.PHONY: axis-dv
axis-dv: axis
	bash dv_axis/run.sh

.PHONY: host
host:
	bash host/test.sh
