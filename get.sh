#!/bin/sh
# Install kp, or update it, with one line. Safe to run again.
#
#   curl -fsSL https://raw.githubusercontent.com/cwkoenigs/kp/main/get.sh | sh
#   sh kp/get.sh                                                                                 from a clone, which is updated and is then the copy in use
#   curl -fsSL https://raw.githubusercontent.com/cwkoenigs/kp/main/get.sh | KP_AGENT=cortex sh      always ask this agent: claude, codex or cortex
#
# It puts kp in ~/dev/kp, or updates the copy that you use already, and links the command and its skills. It adds a line to the
# profile of your shell only when kp would not be found, or when you name an agent. It gets uv when that is missing.
set -eu

main() {
    from=${KP_FROM:-https://github.com/cwkoenigs/kp.git}
    bin=$HOME/.local/bin
    case ${KP_AGENT:-} in ''|claude|codex|cortex) ;; *) stop "KP_AGENT is $KP_AGENT. It can be claude, codex or cortex.";; esac
    if [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then
        stop "Apple's command line tools are missing. Run this, wait until it is done, and paste the line again:  xcode-select --install"
    fi
    for tool in git python3; do command -v $tool >/dev/null 2>&1 || stop "$tool is missing. Install it and paste the line again."; done
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || stop "kp needs Python 3.9 or later, and python3 is $(python3 -V)."

    folder=$HOME/dev/kp                                    # or the copy that the command leads to already
    if [ -L "$bin/kp" ] && [ -f "$bin/kp" ]; then folder=$(python3 -c 'import os, sys; print(os.path.dirname(os.path.realpath(sys.argv[1])))' "$bin/kp"); fi
    here=$(CDPATH='' cd "$(dirname "$0")" && pwd -P)
    if [ "$(basename "$0")" = get.sh ] && [ -d "$here/src/kp" ]; then      # started from a clone: use that one, and update it when it follows a server
        [ "$folder" = "$here" ] || [ ! -L "$bin/kp" ] || [ ! -d "$folder/src/kp" ] || { "$folder/install" --uninstall </dev/null >/dev/null 2>&1; echo "The command led to $folder. Now it leads to $here."; }
        folder=$here
        if [ -z "$(git -C "$folder" status --porcelain 2>&1)" ] && [ "$(git -C "$folder" rev-parse -q --abbrev-ref '@{u}' 2>/dev/null)" = origin/main ]; then
            git -C "$folder" pull -q --ff-only </dev/null || echo "$folder was not updated, see above. It is installed as it is."
        fi
    elif [ -d "$folder/.git" ] && [ -d "$folder/src/kp" ]; then
        branch=$(git -C "$folder" symbolic-ref -q --short HEAD || echo none)
        [ "$branch" = main ] || stop "$folder is on the branch $branch, not on main, so it was left alone. To go back:  git -C $folder switch main"
        said=$(GIT_TERMINAL_PROMPT=0 git -C "$folder" pull -q --ff-only origin main 2>&1) || stop "$folder could not be updated: $said"
    elif [ -e "$folder" ]; then
        stop "$folder is there already and is something else. Move it away and paste the line again."
    else
        mkdir -p "$(dirname "$folder")"
        said=$(GIT_TERMINAL_PROMPT=0 git clone -q "$from" "$folder" 2>&1) || stop "kp could not be downloaded: $said"
    fi

    PATH=$PATH:$bin; before=${PATH%":$bin"}; export PATH
    if ! command -v uv >/dev/null 2>&1; then
        echo "Getting uv, from astral.sh."
        (curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh) >/dev/null 2>&1 && command -v uv >/dev/null 2>&1 || echo "uv could not be installed. Only kp create needs it: https://docs.astral.sh/uv"
    fi
    done=0; said=$("$folder/install" </dev/null 2>&1) || done=$?
    [ $done = 0 ] || printf '%s\n' "$said" >&2
    [ -x "$bin/kp" ] || exit $done
    case ":$before:" in *":$bin:"*) ;; *) add '\.local/bin' 'export PATH="$HOME/.local/bin:$PATH"';; esac
    [ -z "${KP_AGENT:-}" ] || add "export KP_AGENT=$KP_AGENT" "export KP_AGENT=$KP_AGENT"

    case $said in *"works without them"*) echo "The skills for your agent could not be fetched yet. kp works without them. To try again later:  kp setup";; esac
    case $said in *"No agent was found"*) echo "Claude Code, Codex and Cortex Code were not found. Install one of them, and run:  kp setup";; esac
    "$bin/kp" version | sed 's/\. .*/ is ready./'
    echo "Next: ${new:+open a new terminal, }go to the folder of a project and type:  kp   It shows what you can do there, and starts it for you."
    exit $done
}

stop() { echo "$1 Nothing else was changed." >&2; exit 2; }

# The profile gets a line at its end, unless a line that is no comment has the words already.
add() {
    case ${SHELL:-} in */zsh) file=${ZDOTDIR:-$HOME}/.zshrc;; */bash) file=$HOME/.bashrc; [ "$(uname)" != Darwin ] || file=$HOME/.bash_profile;; *) echo "Add this line to the profile of your shell:  $2"; return;; esac
    new=yes
    if ! grep -qs "^[^#]*$1" "$file"; then printf '\n%s\n' "$2" >> "$file"; echo "Added to $file:  $2"; fi
}

new=
main                                                       # at the end, so that half a download does nothing
