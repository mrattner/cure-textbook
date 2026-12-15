out_dir := 'out'

# Compile ConTeXt to PDF
# ERRORS: comma-separated issue categories to trigger nonzero exit code
compile TEX_FILEPATH ERRORS='*':
    #!/usr/bin/env sh
    set -uo pipefail
    # The working directory must be the same as the source file being compiled
    # for component path resolution to work.
    cd $(dirname {{TEX_FILEPATH}})
    context --errors="{{ERRORS}}" --ansi --pipe --nostatistics $(basename {{TEX_FILEPATH}})
    COMPILED_STATUS=$?
    mv *.{tuc,pdf,log,tua} {{justfile_directory()}}/{{out_dir}}
    exit $COMPILED_STATUS

# Fail compilation only on engine/TeX errors
compile-lax TEX_FILEPATH: (compile TEX_FILEPATH 'none')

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

# Run the MetaTeX checker and the ChkTeX linter
check:
    mtxrun --script check *.tex **/*.tex || true
    chktex -q --localrc .chktexrc **/*.tex || true
    @# Disable these rules just in env file
    chktex -q --localrc .chktexrc -n29 -n26 -m27 -m1 *.tex
