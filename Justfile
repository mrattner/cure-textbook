# Must be a direct child of the project root for reference resolution to work
out_dir := 'out'
png_dir := out_dir / 'png'
# Made by `just setup`; has the packages of requirements.txt
python := justfile_directory() / '.venv' / 'bin' / 'python'

[doc('Create the Python environment; again after a Python upgrade or a change to requirements.txt')]
setup:
    python3 -m venv --clear .venv
    @# Only prebuilt wheels: an sdist would run its build code during the install
    {{quote(python)}} -m pip install --quiet --disable-pip-version-check \
        --only-binary :all: -r requirements.txt

_venv:
    @[ -x {{quote(python)}} ] || { echo "No Python environment; run 'just setup'" >&2; exit 1; }

# Add the project's fonts to ConTeXt's font database
fonts:
    #!/usr/bin/env sh
    set -eu
    # Keep the system font folders that OSFONTDIR lists already
    system=$(env -u OSFONTDIR mtxrun --expand-var OSFONTDIR)
    OSFONTDIR={{quote(justfile_directory() / 'fonts')}}"//;$system" mtxrun --script fonts --reload

# TEX_FILEPATH: relative to the invoking directory
# MODE: output mode to enable; also suffixes the output filenames
[doc('Compile ConTeXt in the given mode; fails only on engine errors')]
compile TEX_FILEPATH MODE='': (_build TEX_FILEPATH MODE '')

# ERRORS: comma-separated error log message patterns to trigger a failure
[doc('Compile with an additional pass; reports and fails on more error types')]
compile-checked TEX_FILEPATH MODE='' ERRORS='missing,setup errors': (_build TEX_FILEPATH MODE ERRORS)

_build $TEX_FILEPATH $BUILD_MODE $BUILD_ERRORS:
    #!/usr/bin/env sh
    set -u
    root={{quote(justfile_directory())}}
    out="$root"/{{quote(out_dir)}}

    target="${TEX_FILEPATH%.tex}.tex"
    cd {{quote(invocation_directory())}} || exit 1
    if [ ! -f "$target" ]; then echo "File not found: $target" >&2; exit 1; fi
    cd "$(dirname "$target")" || exit 1
    name=$(basename "$target" .tex)
    job="$name${BUILD_MODE:+-$BUILD_MODE}"

    # Delete output from previous builds on the same target
    mkdir -p "$out" || exit 1
    rm -f "$out/$job".* "$out/$job-error.log"
    rm -rf "$out/$job-export"

    # Manually name and link the output files, because ConTeXt's --result option
    # doesn't apply to failed builds
    ln -s "$PWD/$name.tex" "$out/$job.tex" || exit 1

    # Run a command, add its output to stdout.log, and return the command's status.
    # A pipe returns the status of its last command, tee, so save it in a file
    logged() {
        { "$@" 2>&1; echo $? > "$out/$job.status"; } | tee -a "$out/$job.stdout.log"
        return "$(cat "$out/$job.status" 2>/dev/null || echo 1)"
    }

    run_context() {
        logged context --runpath="$out" ${BUILD_MODE:+--mode="$BUILD_MODE"} --ansilog \
            --nostatistics --directives=system.quitonerror=no "$@" "$out/$job.tex"
    }

    run_context --errors=none
    compiled_status=$?

    # Check in a separate pass, after references are resolved
    checked=
    if [ "$compiled_status" -eq 0 ] && [ -n "$BUILD_ERRORS" ]; then
        checked=yes
        run_context --once --errors="$BUILD_ERRORS" \
            --trackers=system.jobfiles,structures.referencing
        compiled_status=$?
    fi

    # Python finds the build_log modules from the project root
    cd "$root" || exit 1

    # ConTeXt only strips ANSI color codes from the log of a successful run,
    # so remove them manually: the log is plain text, unlike stdout.log
    [ ! -f "$out/$job.log" ] || python3 -m build_log.decolor "$out/$job.log"

    if [ -n "$checked" ]; then
        logged python3 -m build_log.check "$out/$job.log" "$BUILD_ERRORS"
        check_status=$?
        [ "$compiled_status" -ne 0 ] || compiled_status=$check_status
    fi

    # Comes last, so that the end of the output is enough to judge the build
    logged python3 -m build_log.summary "$out/$job.log" "$out/$job.pdf" "$compiled_status"

    rm -f "$out/$job.tex" "$out/$job.status"
    exit "$compiled_status"

# TEX_FILEPATH: product file, in the same directory as its epub.yaml
[doc('Build the EPUB edition and check it')]
epub TEX_FILEPATH='OrganicJapanese-en/product.tex': _venv (compile TEX_FILEPATH 'epub')
    #!/usr/bin/env sh
    set -eu
    target={{quote(TEX_FILEPATH)}}
    cd {{quote(invocation_directory())}}
    metadata="$(cd "$(dirname "$target")" && pwd)/epub.yaml"
    job="$(basename "${target%.tex}")-epub"
    # The filters are modules of epub_builder, found from the project root
    cd {{quote(justfile_directory())}}
    out={{quote(out_dir)}}
    xml="$out/$job-export/$job-raw.xml"
    python={{quote(python)}}

    # The pinned panflute must support the installed Pandoc
    pandoc --version | "$python" -m epub_builder.pandoc_check
    # ConTeXt's export can lose text that the PDF of the same run has
    pdftotext -enc UTF-8 "$out/$job.pdf" - | "$python" -m epub_builder.lost_text pdf "$xml"
    "$python" -m epub_builder.export_html "$xml" > "$out/$job.html"
    # Pandoc finds the `panflute` filter command in the venv
    PATH="$(dirname "$python"):$PATH" pandoc --defaults epub_builder/defaults.yaml \
        --metadata-file "$metadata" "$out/$job.html" --output "$out/$job.epub"
    "$python" -m epub_builder.lost_text epub "$xml" "$out/$job.epub"
    echo "Checking $out/$job.epub"
    epubcheck --quiet "$out/$job.epub"
    echo "EPUB OK: $out/$job.epub"

# Run the tests of the EPUB builder
test: _venv
    {{quote(python)}} -m unittest discover -s epub_builder/tests -t .

# Remove all files in the output dir
clean:
    rm -f {{justfile_directory()}}/{{out_dir}}/*.*
    rm -rf {{justfile_directory()}}/{{out_dir}}/*-export

# Convert the referenced image to PNG and save as next figure no., then move the original
nextfigure $IMAGE_NAME:
    #!/usr/bin/env sh
    set -eu
    # Find name of highest existing figure no.
    last=$(ls media/figure*.png | sort | tail -n1)
    if [ -z "$last" ]; then echo "No figure*.png files in media/" >&2; exit 1; fi
    # Extract everything after 'figure'
    num=${last##*figure}
    # Strip the suffix '.png'
    num=${num%.png}
    echo "Last figure was figure$num"
    # Remove padded zeros before incrementing
    num=$(echo "$num" | sed 's/^0*//')
    num=$((num + 1))
    # Re-pad to 4 digits
    nextfig=$(printf "figure%04d.png" "$num")
    dwebp "docs/media/$IMAGE_NAME.webp" -o "media/$nextfig"
    mv "docs/media/$IMAGE_NAME.webp" {{quote(justfile_directory())}}

# REGION: full | top | bottom | left | right | tl | tr | bl | br
[doc('Render one page or region of the compiled PDF to PNG')]
snapshot $PAGE $REGION='full' $TAG='' $PDF=(out_dir / 'product.pdf'):
    #!/usr/bin/env sh
    set -eu
    # Check the arguments, so that this recipe is safe to run unattended. Don't insert
    # them with double braces: that would let the shell run their contents.
    case "$PAGE" in
        ''|*[!0-9]*) echo "PAGE must be a number, not '$PAGE'" >&2; exit 1 ;;
    esac
    case "$TAG" in
        *[!A-Za-z0-9._-]*) echo "TAG can only contain letters, digits and . _ -" >&2; exit 1 ;;
    esac
    if [ ! -f "$PDF" ]; then echo "File not found: $PDF" >&2; exit 1; fi
    case "$REGION" in
        full)   fx=0;   fy=0;   fw=1;   fh=1   ;;
        top)    fx=0;   fy=0;   fw=1;   fh=0.5 ;;
        bottom) fx=0;   fy=0.5; fw=1;   fh=0.5 ;;
        left)   fx=0;   fy=0;   fw=0.5; fh=1   ;;
        right)  fx=0.5; fy=0;   fw=0.5; fh=1   ;;
        tl)     fx=0;   fy=0;   fw=0.5; fh=0.5 ;;
        tr)     fx=0.5; fy=0;   fw=0.5; fh=0.5 ;;
        bl)     fx=0;   fy=0.5; fw=0.5; fh=0.5 ;;
        br)     fx=0.5; fy=0.5; fw=0.5; fh=0.5 ;;
        *) echo "Unknown region '$REGION'" >&2; exit 1 ;;
    esac
    # Page size in pt for this specific page
    size=$(pdfinfo -f "$PAGE" -l "$PAGE" "$PDF" | awk '/^Page.*size:/ {print $4, $6; exit}')
    if [ -z "$size" ]; then echo "Page $PAGE not found in $PDF" >&2; exit 1; fi
    set -- $(echo "$size $fx $fy $fw $fh" | awk '{
        rw = $1 * $5; rh = $2 * $6
        long = (rw > rh) ? rw : rh
        dpi = int(1500 * 72 / long)
        s = dpi / 72
        printf "%d %d %d %d %d\n", dpi, $1*$3*s, $2*$4*s, rw*s, rh*s
    }')
    dpi=$1; x=$2; y=$3; w=$4; h=$5
    mkdir -p "{{png_dir}}"
    png="{{png_dir}}/p$PAGE-$REGION${TAG:+-$TAG}"
    pdftoppm -f "$PAGE" -l "$PAGE" -r "$dpi" -x "$x" -y "$y" -W "$w" -H "$h" \
        -png -singlefile "$PDF" "$png"
    echo "$png.png (${w}x${h} px @ ${dpi} dpi)"

# Run the MetaTeX checker and the ChkTeX linter
check:
    mtxrun --script check *.tex **/*.tex || true
    chktex -q --localrc .chktexrc **/*.tex || true
    @# Disable these rules just in env file
    chktex -q --localrc .chktexrc -n29 -n26 -m27 -m1 *.tex
