#!/bin/zsh
# One-time Mac setup: link the `factory` command into ~/bin and put ~/bin on the PATH.
set -e
REPO="$HOME/repos/Content-Factory"
mkdir -p "$HOME/bin"
chmod +x "$REPO/bin/factory"
ln -sf "$REPO/bin/factory" "$HOME/bin/factory"     # a link, not a copy
LINE='export PATH="$HOME/bin:$PATH"'
if ! grep -qxF "$LINE" "$HOME/.zshrc" 2>/dev/null; then
  print -r -- "$LINE" >> "$HOME/.zshrc"
  echo "Added ~/bin to your PATH in ~/.zshrc"
fi
echo "Mac setup complete. Open a new Terminal window, then run: factory status"
