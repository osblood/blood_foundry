# The targets have the names of the standard Hero Makefile. That one builds with lab and cargo,
# which do not build Blood, so this one calls `blood`.

NAME    := blood_foundry
# One program: hfoundry, the server and the command line. The server keeps the name blood_foundry.
PROGRAM := hfoundry
BLOOD   ?= $(or $(shell command -v blood),$(HOME)/.local/blood/blood)
export PATH := $(dir $(BLOOD)):$(PATH)
ifeq ($(shell command -v clang >/dev/null 2>&1 || echo no),no)
  ifneq ($(wildcard $(HOME)/.local/blood-ui/bin/ui-clang),)
    export BLOOD_CC ?= $(HOME)/.local/blood-ui/bin/ui-clang
  endif
endif
BIN     := $(or $(PATH_BIN),$(HOME)/hero/bin)
OSCHEMA_REPO ?= ../blood_oschema
OSCHEMA := $(OSCHEMA_REPO)/target/bin/oschema
# The contract is that of hero_foundry, and its schemas are here once.
GEN     := services/hero_foundry/oschemas hero_foundry server foundry_server
# What goes in the program: services/NAME, with a copy of those schemas, for a link can not be packed.
# The folder is named after what is in it, so an old file never stays between new ones.
PACKED   = target/pack/$(shell cd services && find -L $(NAME)/service.otoml $(NAME)/oschemas -type f | LC_ALL=C sort | xargs cksum | cat - ../Makefile | cksum | cut -d' ' -f1)
LINES   ?= 100
# The commit goes in only when all is committed: another name would be a lie.
COMMIT  := $(shell [ -z "$$(git status --porcelain 2>/dev/null)" ] && git rev-parse HEAD 2>/dev/null)

.DEFAULT_GOAL := help
include lib.mk
.PHONY: help gen gen-check pack generator carry build install check lint test test-integration test-happs test-compat test-compat-big test-all bench run start stop restart status logs clean push

help: ## Show this list
	@awk '/^##@/ {printf "\n%s\n", substr($$0, 5)} /^[a-z-]+:.*## / {n = $$1; sub(/:.*/, "", n); d = $$0; sub(/.*## /, "", d); printf "  make %-18s %s\n", n, d}' $(MAKEFILE_LIST)

##@ Build
gen: carry ## Write server/gen from services/: the code. Commit it. What is packed in the program comes with each build
	@$(OSCHEMA) gen $(GEN)

generator: libs
	@[ -e $(OSCHEMA_REPO)/lib.mk ] || lab repo pull blood_code/blood_oschema
	@$(MAKE) --no-print-directory -C $(OSCHEMA_REPO) generator > /dev/null

# What names the commit is made at each build and is not in Git: a file in Git cannot hold its own commit.
carry: generator pack
	@printf '/// Written by make: empty when something was not committed.\nnamespace foundry_server\n\npub const COMMIT: str = "$(COMMIT)"\n' > target/stamp.new
	@cmp -s target/stamp.new server/stamp.blood || cp target/stamp.new server/stamp.blood
	@$(OSCHEMA) meta $(PACKED)/services/$(NAME) $(NAME) server foundry_server "$(COMMIT)"

pack:
	@mkdir -p $(PACKED)/services/$(NAME)/oschemas
	@cp services/$(NAME)/service.otoml $(PACKED)/services/$(NAME)/
	@# The screens for the Blood Navigator.
	@rm -rf $(PACKED)/services/$(NAME)/happs2 && cp -R services/$(NAME)/happs2 $(PACKED)/services/$(NAME)/
	@cp -RL services/$(NAME)/oschemas/. $(PACKED)/services/$(NAME)/oschemas/
	@# The sentences for AI name the service they are of, and here that is this one.
	@cd services/$(NAME)/oschemas/ && for f in $$(find . -name '*.otoml'); do sed 's/^\(module *= *\)"hero_foundry"/\1"$(NAME)"/' $$f > $(CURDIR)/$(PACKED)/services/$(NAME)/oschemas/$$f; done

gen-check: carry ## Fail when server/gen is not what services/ says (after `make gen`)
	@$(OSCHEMA) check $(GEN)

build: carry ## The server and the command line, in target/
	@mkdir -p target
	$(BLOOD) build foundry_server.main -o target/hfoundry

install: build ## Build and put it in ~/hero/bin
	@# A new file, then a rename: macOS stops a program whose file is written over while it runs.
	@mkdir -p $(BIN)
	cp target/hfoundry $(BIN)/$(PROGRAM).new && mv -f $(BIN)/$(PROGRAM).new $(BIN)/$(PROGRAM)

##@ Check and test
check: libs libs-check gen-check ## Types, and whether lib/ is what blood_lib has committed
	$(BLOOD) --all-errors check

lint: carry ## What the linter says of our own code
	@out=$$(blood lint 2>&1 | grep -E "lint\[" | grep -vE "^(lib/|.*/gen/)" || true); [ -z "$$out" ] || { echo "$$out"; exit 1; }

test: carry ## Unit tests: they need no running service
	$(BLOOD) test

test-integration: carry ## Server and client, both Blood, with the real hero_router
	integration_tests/server/run.sh

test-happs: ## The happs Foundry and Files, used as a person does, on the foundry that runs here. Needs hnav
	python3 integration_tests/ui/happs.py

test-compat: carry ## Blood and Rust on the same files (builds Rust the first time)
	integration_tests/compatibility/run.sh

test-compat-big: carry ## The same with very large files (slow)
	integration_tests/compatibility/run.sh big

test-all: check lint test test-integration test-compat ## All but the slow one

bench: build ## Time, CPU and memory of this server; RUST=<hero_foundry> measures that beside it
	$(BLOOD) build foundry_bench.main -o target/foundry_bench
	integration_tests/benchmark/run.sh blood=blood:target/hfoundry $(if $(RUST),rust=rust:$(RUST))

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

push: libs-pushed ## Commit all and push this branch: make push M='why'
	@[ -n "$(M)" ] || { echo "say why: make push M='...'"; exit 1; }
	lab repo push -m "$(M)"
