# Resume builds and checks. LaTeX aux files go to build/; finished PDFs land next to their sources.
#
#   make                   build main.tex -> <CANDIDATE>_Resume.pdf
#   make new NAME=acme     start applications/not-applied/acme/ as a copy of main.tex
#   make new NAME=acme BASE=other   copy other.tex instead (a second base resume, if you keep one)
#   make acme              build applications/*/acme/resume.tex
#   make check             check the master resume
#   make check-acme        check an application: all deterministic stages, plus page images for the reviewers
#   make move NAME=acme TO=applied   change status (not-applied, applied, interviewing, rejected)
#   make all / make clean
#
# Applications live in applications/<status>/<company>/. Targets take just the company name, so moving a folder
# between statuses never changes a command.

include config.mk

PDF_NAME := $(CANDIDATE)_Resume.pdf
LATEXMK  := latexmk -pdf -interaction=nonstopmode -halt-on-error -silent
CHECK    := python3 tools/resumecheck
STATUSES := not-applied applied interviewing rejected
APPDIRS  := $(patsubst %/resume.tex,%,$(wildcard applications/*/*/resume.tex))
APPS     := $(notdir $(APPDIRS))
appdir    = $(filter %/$(1),$(APPDIRS))
BASE     ?= main
IGNORE   := $(foreach c,$(CHECK_IGNORE),--ignore $(c))

# Every resume can \input{preamble} from any folder.
export TEXINPUTS := $(CURDIR):

.PHONY: main all new move clean check $(APPS) $(addprefix check-,$(APPS))

main:
	$(LATEXMK) -outdir=build/main main.tex
	cp build/main/main.pdf $(PDF_NAME)

$(APPS):
	$(LATEXMK) -cd -outdir=$(CURDIR)/build/$@ $(call appdir,$@)/resume.tex
	cp build/$@/resume.pdf $(call appdir,$@)/$(PDF_NAME)

all: main $(APPS)

check: main
	pdftoppm -r 100 -png $(PDF_NAME) build/main/page
	$(CHECK) $(PDF_NAME) --max-pages $(MASTER_PAGES) --max-gap $(MAX_GAP_IN) --tex main.tex --out-dir build/main $(IGNORE)

# Renders the pages first, so the reviewer agents have images even when a check FAILs.
$(addprefix check-,$(APPS)): check-%: % main
	pdftoppm -r 100 -png $(call appdir,$*)/$(PDF_NAME) build/$*/page
	$(CHECK) $(call appdir,$*)/$(PDF_NAME) --max-pages $(APP_PAGES) --max-gap $(MAX_GAP_IN) \
	  --keywords $(call appdir,$*)/keywords.txt --keyword-min $(KEYWORD_MIN) \
	  $(if $(wildcard $(call appdir,$*)/posting.txt),--posting $(call appdir,$*)/posting.txt) \
	  --tex $(call appdir,$*)/resume.tex --master $(PDF_NAME) --out-dir build/$* $(IGNORE)

new:
	@test -n "$(NAME)" || { echo "usage: make new NAME=<company> [BASE=main]"; exit 1; }
	@test -f $(BASE).tex || { echo "no base $(BASE).tex"; exit 1; }
	@test -z "$(wildcard applications/*/$(NAME))" || { echo "$(wildcard applications/*/$(NAME)) already exists"; exit 1; }
	mkdir -p applications/not-applied/$(NAME)
	{ echo "% Tailored resume for $(NAME), copied from $(BASE).tex on $$(date +%F)."; \
	  sed -e '/^% MASTER RESUME/,/^$$/d' -e '/^\\end{document}/q' $(BASE).tex; \
	} > applications/not-applied/$(NAME)/resume.tex
	printf '%s\n' \
	  "# Keywords from the job posting, worded exactly as the posting words them. One per line." \
	  "# Alternatives on one line: Model Predictive Control | MPC" \
	  "# Lines under [preferred] count toward a separate score and never FAIL the check." \
	  "[required]" "" "[preferred]" > applications/not-applied/$(NAME)/keywords.txt
	@echo "Created applications/not-applied/$(NAME)/. Save the posting as posting.txt there, fill keywords.txt, then: make check-$(NAME)"

# git mv keeps history; untracked folders get a plain mv.
move:
	@test -n "$(NAME)" -a -n "$(TO)" || { echo "usage: make move NAME=<company> TO=<$(STATUSES)>"; exit 1; }
	@test -d applications/$(TO) || { echo "no status folder applications/$(TO) (use one of: $(STATUSES))"; exit 1; }
	@src="$(wildcard applications/*/$(NAME))"; test -n "$$src" || { echo "no applications/*/$(NAME)"; exit 1; }; \
	  if git ls-files --error-unmatch "$$src" >/dev/null 2>&1; then git mv "$$src" applications/$(TO)/; else mv "$$src" applications/$(TO)/; fi; \
	  echo "$$src -> applications/$(TO)/$(NAME)"

clean:
	rm -rf build
