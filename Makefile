# The targets have the names of the standard Hero Makefile. That one builds with lab and cargo,
# which do not build Blood, so this one calls `blood`.

NAME    := blood_foundry
BLOOD   ?= $(or $(shell command -v blood),$(HOME)/.local/blood/blood)
export PATH := $(dir $(BLOOD)):$(PATH)
BIN     := $(or $(PATH_BIN),$(HOME)/hero/bin)
SOCKET  := $(or $(PATH_SOCKETS),$(HOME)/hero/var/sockets)/local/$(NAME)/rpc_bin.sock
LINES   ?= 100

.DEFAULT_GOAL := help
include lib.mk
.PHONY: help build install check lint test test-integration test-compat test-compat-big test-all bench run start stop restart status logs clean push

help: ## Show this list
	@awk '/^##@/ {printf "\n%s\n", substr($$0, 5)} /^[a-z-]+:.*## / {n = $$1; sub(/:.*/, "", n); d = $$0; sub(/.*## /, "", d); printf "  make %-18s %s\n", n, d}' $(MAKEFILE_LIST)

##@ Build
build: libs ## The server and the command line client, in target/
	@mkdir -p target
	blood build foundry_server.main -o target/foundry_server
	blood build foundry_client.main -o target/foundry_client

install: build ## Build and put both in ~/hero/bin
	install -D target/foundry_server $(BIN)/$(NAME)
	install -D target/foundry_client $(BIN)/$(NAME)_client

##@ Check and test
check: libs libs-check ## Types, and whether lib/ is what blood_lib has committed
	blood --all-errors check

lint: libs ## What the linter says of our own code
	@out=$$(blood lint 2>&1 | grep -E "lint\[" | grep -vE "^(lib/|.*/gen/)" || true); [ -z "$$out" ] || { echo "$$out"; exit 1; }

test: libs ## Unit tests: they need no running service
	blood test

test-integration: libs ## Server and client, both Blood, with the real hero_router
	integration_tests/server/run.sh

test-compat: libs ## Blood and Rust on the same files (builds Rust the first time)
	integration_tests/compatibility/run.sh

test-compat-big: libs ## The same with very large files (slow)
	integration_tests/compatibility/run.sh big

test-all: check lint test test-integration test-compat ## All but the slow one

bench: build ## Time, CPU and memory of this server; RUST=<hero_foundry> measures that beside it
	blood build foundry_bench.main -o target/foundry_bench
	integration_tests/benchmark/run.sh blood=blood:target/foundry_server $(if $(RUST),rust=rust:$(RUST))

##@ Run
run: install ## Build, install and restart it
	@hero_proc -q service stop $(NAME) 2>/dev/null || true
	@$(MAKE) --no-print-directory start

start: ## Start it, through hero_proc
	@[ -x $(BIN)/$(NAME) ] || { echo "not installed: make run"; exit 1; }
	@hero_proc -q service add $(NAME) --description "Foundry repositories, served by Blood" --after hero_router
	@hero_proc -q service add-job $(NAME) $(NAME) --exec "exec $(BIN)/$(NAME)"
	@hero_proc service start $(NAME)
	@for i in $$(seq 100); do $(BIN)/$(NAME)_client $(NAME) list >/dev/null 2>&1 && { echo "answers at $(SOCKET)"; exit 0; }; sleep 0.1; done; echo "it does not answer: make logs"; exit 1

stop: ## Stop it
	@hero_proc service stop $(NAME)

restart: stop start ## Stop and start it

status: ## Does it run?
	@hero_proc service status $(NAME)

logs: ## The last LINES lines
	@hero_proc service logs $(NAME) -n $(LINES)

##@ Repo
clean: ## Remove what was built in target/. Repositories and the running server stay
	rm -rf target

push: libs-pin ## Commit all and push this branch: make push M='why'
	@[ -n "$(M)" ] || { echo "say why: make push M='...'"; exit 1; }
	lab repo push -m "$(M)"
