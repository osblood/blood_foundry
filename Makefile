# The targets have the names of the standard Hero Makefile. That one builds with lab and cargo,
# which do not build Blood, so this one calls `blood`.

NAME    := blood_foundry
# The programs: hfoundry (the service), hfoundry_client and hfoundry_app. The service keeps the name blood_foundry.
PROGRAM := hfoundry
BLOOD   ?= $(or $(shell command -v blood),$(HOME)/.local/blood/blood)
export PATH := $(dir $(BLOOD)):$(PATH)
BIN     := $(or $(PATH_BIN),$(HOME)/hero/bin)
OSCHEMA_REPO ?= ../blood_oschema
OSCHEMA := $(OSCHEMA_REPO)/target/bin/oschema
# The contract is that of hero_foundry, and its schemas are here once.
GEN     := services/hero_foundry/oschemas hero_foundry server foundry_server
# What goes in the program: services/NAME, with a copy of those schemas, for a link can not be packed.
# The folder is named after what is in it, so an old file never stays between new ones.
PACKED   = target/pack/$(shell cd services && find -L $(NAME)/service.otoml $(NAME)/oschemas -type f | LC_ALL=C sort | xargs cksum | cat - ../Makefile | cksum | cut -d' ' -f1)
LINES   ?= 100

.DEFAULT_GOAL := help
include lib.mk
.PHONY: help gen gen-check pack build install check lint test test-integration test-desktop app install-app test-compat test-compat-big test-all bench run start stop restart status logs clean push

help: ## Show this list
	@awk '/^##@/ {printf "\n%s\n", substr($$0, 5)} /^[a-z-]+:.*## / {n = $$1; sub(/:.*/, "", n); d = $$0; sub(/.*## /, "", d); printf "  make %-18s %s\n", n, d}' $(MAKEFILE_LIST)

##@ Build
gen: libs pack ## Write server/gen from services/: the code, and the files that go in the program
	@[ -e $(OSCHEMA_REPO)/lib.mk ] || lab repo pull blood_code/blood_oschema
	@$(MAKE) --no-print-directory -C $(OSCHEMA_REPO) generator > /dev/null
	@$(OSCHEMA) gen $(GEN)
	@$(OSCHEMA) meta $(PACKED)/services/$(NAME) $(NAME) server foundry_server ""

pack:
	@mkdir -p $(PACKED)/services/$(NAME)/oschemas $(PACKED)/gen
	@cp services/$(NAME)/service.otoml $(PACKED)/services/$(NAME)/
	@cp -RL services/$(NAME)/oschemas/. $(PACKED)/services/$(NAME)/oschemas/
	@# The sentences for AI name the service they are of, and here that is this one.
	@cd services/$(NAME)/oschemas/ && for f in $$(find . -name '*.otoml'); do sed 's/^\(module *= *\)"hero_foundry"/\1"$(NAME)"/' $$f > $(CURDIR)/$(PACKED)/services/$(NAME)/oschemas/$$f; done

gen-check: pack ## Fail when server/gen is not what services/ says (after `make gen`)
	@$(OSCHEMA) check $(GEN)
	@$(OSCHEMA) meta $(PACKED)/services/$(NAME) $(NAME) $(PACKED) foundry_server "" > /dev/null
	@for f in $(PACKED)/gen/carried*; do cmp -s $$f server/gen/$${f##*/} || { echo "server/gen/$${f##*/} is old: make gen"; exit 1; }; done

build: libs ## The server and the command line client, in target/
	@mkdir -p target
	$(BLOOD) build foundry_server.main -o target/foundry_server
	$(BLOOD) build foundry_client.main -o target/foundry_client

install: build install-app ## Build and put the three programs in ~/hero/bin
	@# A new file, then a rename: macOS stops a program whose file is written over while it runs.
	@mkdir -p $(BIN)
	cp target/foundry_server $(BIN)/$(PROGRAM).new && mv -f $(BIN)/$(PROGRAM).new $(BIN)/$(PROGRAM)
	cp target/foundry_client $(BIN)/$(PROGRAM)_client.new && mv -f $(BIN)/$(PROGRAM)_client.new $(BIN)/$(PROGRAM)_client

app: libs ## The window, in target/foundry_app
	@mkdir -p target
	$(BLOOD) build foundry_app.main -o target/foundry_app

install-app: app ## Build the window and put it in ~/hero/bin, as hfoundry_app
	@mkdir -p $(BIN)
	cp target/foundry_app $(BIN)/$(PROGRAM)_app.new && mv -f $(BIN)/$(PROGRAM)_app.new $(BIN)/$(PROGRAM)_app

##@ Check and test
check: libs libs-check gen-check ## Types, and whether lib/ is what blood_lib has committed
	$(BLOOD) --all-errors check

lint: libs ## What the linter says of our own code
	@out=$$(blood lint 2>&1 | grep -E "lint\[" | grep -vE "^(lib/|.*/gen/)" || true); [ -z "$$out" ] || { echo "$$out"; exit 1; }

test: libs ## Unit tests: they need no running service
	$(BLOOD) test

test-integration: libs ## Server and client, both Blood, with the real hero_router
	integration_tests/server/run.sh

test-desktop: app ## The window, used as a person does, on the foundry that runs here (make run)
	python3 integration_tests/desktop/window.py target/foundry_app

test-compat: libs ## Blood and Rust on the same files (builds Rust the first time)
	integration_tests/compatibility/run.sh

test-compat-big: libs ## The same with very large files (slow)
	integration_tests/compatibility/run.sh big

test-all: check lint test test-integration test-compat ## All but the slow one

bench: build ## Time, CPU and memory of this server; RUST=<hero_foundry> measures that beside it
	$(BLOOD) build foundry_bench.main -o target/foundry_bench
	integration_tests/benchmark/run.sh blood=blood:target/foundry_server $(if $(RUST),rust=rust:$(RUST))

##@ Run
run: install ## Build, install and restart it
	@$(BIN)/$(PROGRAM) --restart

start: ## Start it, through hero_proc
stop: ## Stop it
restart: ## Stop and start it
status: ## Does it run?
start stop restart status:
	@[ -x $(BIN)/$(PROGRAM) ] || { echo "not installed: make run"; exit 1; }
	@$(BIN)/$(PROGRAM) --$@

logs: ## The last LINES lines
	@$(BIN)/$(PROGRAM) --logs -n $(LINES)

##@ Repo
clean: ## Remove what was built in target/. Repositories and the running server stay
	rm -rf target

push: libs-pin ## Commit all and push this branch: make push M='why'
	@[ -n "$(M)" ] || { echo "say why: make push M='...'"; exit 1; }
	lab repo push -m "$(M)"
