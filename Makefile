# The targets have the names of the standard Hero Makefile. That one builds with lab and cargo,
# which do not build Blood, so this one calls `blood`.

NAME    := blood_foundry
# The two programs: hfoundry (the server and the command line) and hfoundry_ui (the window only).
# The server keeps the name blood_foundry.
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
.PHONY: help gen gen-check pack generator carry build install check lint test test-integration test-happs test-ui test-ui-harness ui-qa ui install-ui test-compat test-compat-big test-all bench run start stop restart status logs clean push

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

install: build install-ui ## Build and put the two programs in ~/hero/bin
	@# A new file, then a rename: macOS stops a program whose file is written over while it runs.
	@mkdir -p $(BIN)
	cp target/hfoundry $(BIN)/$(PROGRAM).new && mv -f $(BIN)/$(PROGRAM).new $(BIN)/$(PROGRAM)

ui: carry ## The window, in target/hfoundry_ui
	@mkdir -p target
	@$(BLOOD_LIB)/scripts/build_window.py foundry_ui.main target/hfoundry_ui.new && mv -f target/hfoundry_ui.new target/hfoundry_ui

# The build farm makes `release` and then this one, and takes the programs that stand in target/.
.PHONY: app
app: ui

install-ui: ui ## Build the window and put it in ~/hero/bin, as hfoundry_ui
	@mkdir -p $(BIN)
	cp target/hfoundry_ui $(BIN)/$(PROGRAM)_ui.new && mv -f $(BIN)/$(PROGRAM)_ui.new $(BIN)/$(PROGRAM)_ui

##@ Check and test
check: libs libs-check gen-check ## Types, and whether lib/ is what blood_lib has committed
	$(BLOOD) --all-errors check

lint: carry ## What the linter says of our own code
	@out=$$(blood lint 2>&1 | grep -E "lint\[" | grep -vE "^(lib/|.*/gen/)" || true); [ -z "$$out" ] || { echo "$$out"; exit 1; }

test: carry ## Unit tests: they need no running service
	$(BLOOD) test

test-integration: carry ## Server and client, both Blood, with the real hero_router
	integration_tests/server/run.sh

UI_HOME ?= $(HOME)/.local/blood-ui

test-ui-harness: ui ## Run hostless UI harness & effect tests in staged window workspace
	@cd target/window-$$(sed -n 's/.*toolchain: "\([^"]*\)".*/\1/p' workspace.blood) && BLOOD_CC="$(BLOOD_CC)" $(BLOOD) test --guard ui

ui-qa: ui ## Capture light and dark Foundry QA PNGs and loading strip and validate each PNG
	@mkdir -p target/snaps
	@scenes="$$($(wildcard $(UI_HOME)/bin/ui-run) target/hfoundry_ui --list-scenes)"; \
	for s in repos_empty repos_loading repos_populated repos_error repo_code repo_issues repo_board; do \
	  echo "$$scenes" | grep -qx "$$s" || { echo "Missing scene: $$s" >&2; exit 1; }; \
	done
	@for s in repos_empty repos_loading repos_populated repos_error repo_code repo_issues repo_board; do \
	  for th in light dark; do \
	    $(wildcard $(UI_HOME)/bin/ui-run) target/hfoundry_ui --scene $$s --theme $$th --size 1280x860 --motion instant --snap target/snaps/$${s}_$${th}.png || exit 1; \
	  done; \
	done
	@$(wildcard $(UI_HOME)/bin/ui-run) target/hfoundry_ui --scene repos_loading --theme light --size 1280x820 --frames 24 --strip target/snaps/repos_loading_light_strip.png
	@$(wildcard $(UI_HOME)/bin/ui-run) target/hfoundry_ui --scene repos_loading --theme dark --size 1280x820 --frames 24 --strip target/snaps/repos_loading_dark_strip.png
	@python3 -c 'import pathlib, struct; files = [f"target/snaps/{s}_{t}.png" for s in ("repos_empty","repos_loading","repos_populated","repos_error","repo_code","repo_issues","repo_board") for t in ("light","dark")] + ["target/snaps/repos_loading_light_strip.png", "target/snaps/repos_loading_dark_strip.png"]; bad = [f for f in files if not pathlib.Path(f).read_bytes().startswith(b"\x89PNG\r\n\x1a\n") or len(pathlib.Path(f).read_bytes()) <= 2048 or struct.unpack(">II", pathlib.Path(f).read_bytes()[16:24])[0] < 1280]; assert not bad, f"invalid pngs: {bad}"; print(f"OK: verified {len(files)} PNG captures in target/snaps/")'

test-happs: ## The happs Foundry and Files, used as a person does, on the foundry that runs here. Needs hnav
	python3 integration_tests/ui/happs.py

test-ui: ui test-happs ## The same, and the window hfoundry_ui
	python3 integration_tests/ui/window.py target/hfoundry_ui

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
