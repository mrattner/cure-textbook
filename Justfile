out_dir := 'out'

# MODE: Output mode to enable; also suffixes the output filenames
# ERRORS: comma-separated issue categories to trigger a build failure
[doc('Compile ConTeXt in the given mode')]
compile TEX_FILEPATH MODE='' ERRORS='none':
    #!/usr/bin/env sh
    set -uo pipefail
    # The working directory must be the same as the source file being compiled
    # for component path resolution to work.
    cd $(dirname {{TEX_FILEPATH}})
    name=$(basename {{TEX_FILEPATH}} .tex)
    mode='{{MODE}}'
    context --errors="{{ERRORS}}" ${mode:+--mode="$mode"} --ansi --pipe --nostatistics "$name.tex"
    COMPILED_STATUS=$?
    # Can't use context's --result option for adding a suffix because it doesn't
    # rename the files if the build fails.
    for ext in tuc pdf log tua; do
        if [ -f "$name.$ext" ]; then
            mv "$name.$ext" "{{justfile_directory()}}/{{out_dir}}/$name${mode:+-$mode}.$ext"
        fi
    done
    exit $COMPILED_STATUS

# Remove all files in the output dir
clean:
    rm -f {{justfile_directory()}}/{{out_dir}}/*.*

# Convert the referenced image to PNG and save as next figure no.
nextfigure IMAGE_NAME:
    #!/usr/bin/env sh
    set -euo pipefail
    # Find name of highest existing figure no.
    last=$(ls media/figure*.png | sort | tail -n1)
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
    dwebp docs/media/{{IMAGE_NAME}}.webp -o media/$nextfig
    mv docs/media/{{IMAGE_NAME}}.webp {{justfile_directory()}}

# REGION: full | top | bottom | left | right | tl | tr | bl | br
[doc('Render one page or region of the compiled PDF to PNG')]
snapshot PAGE REGION='full' TAG='' PDF=(out_dir / 'product.pdf'):
    #!/usr/bin/env sh
    set -euo pipefail
    case "{{REGION}}" in
        full)   fx=0;   fy=0;   fw=1;   fh=1   ;;
        top)    fx=0;   fy=0;   fw=1;   fh=0.5 ;;
        bottom) fx=0;   fy=0.5; fw=1;   fh=0.5 ;;
        left)   fx=0;   fy=0;   fw=0.5; fh=1   ;;
        right)  fx=0.5; fy=0;   fw=0.5; fh=1   ;;
        tl)     fx=0;   fy=0;   fw=0.5; fh=0.5 ;;
        tr)     fx=0.5; fy=0;   fw=0.5; fh=0.5 ;;
        bl)     fx=0;   fy=0.5; fw=0.5; fh=0.5 ;;
        br)     fx=0.5; fy=0.5; fw=0.5; fh=0.5 ;;
        *) echo "Unknown region '{{REGION}}'" >&2; exit 1 ;;
    esac
    # Page size in pt for this specific page
    size=$(pdfinfo -f {{PAGE}} -l {{PAGE}} "{{PDF}}" | awk '/^Page.*size:/ {print $4, $6; exit}')
    if [ -z "$size" ]; then echo "Page {{PAGE}} not found in {{PDF}}" >&2; exit 1; fi
    set -- $(echo "$size $fx $fy $fw $fh" | awk '{
        rw = $1 * $5; rh = $2 * $6
        long = (rw > rh) ? rw : rh
        dpi = int(1500 * 72 / long)
        s = dpi / 72
        printf "%d %d %d %d %d\n", dpi, $1*$3*s, $2*$4*s, rw*s, rh*s
    }')
    dpi=$1; x=$2; y=$3; w=$4; h=$5
    mkdir -p {{out_dir}}/png
    name="p{{PAGE}}-{{REGION}}"
    [ -n "{{TAG}}" ] && name="$name-{{TAG}}"
    pdftoppm -f {{PAGE}} -l {{PAGE}} -r "$dpi" -x "$x" -y "$y" -W "$w" -H "$h" \
        -png -singlefile "{{PDF}}" "{{out_dir}}/png/$name"
    echo "{{out_dir}}/png/$name.png (${w}x${h} px @ ${dpi} dpi)"

# Run the MetaTeX checker and the ChkTeX linter
check:
    mtxrun --script check *.tex **/*.tex || true
    chktex -q --localrc .chktexrc **/*.tex || true
    @# Disable these rules just in env file
    chktex -q --localrc .chktexrc -n29 -n26 -m27 -m1 *.tex
