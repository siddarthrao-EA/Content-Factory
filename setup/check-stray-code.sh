#!/usr/bin/env bash
# Lists code files that live outside the repos (Rev 5 §11: every code file has one home).
# Works on the HP and the Mac. Prints nothing if everything is where it belongs.
find "$HOME" \
  \( -path "$HOME/repos" -o -path "$HOME/.*" -o -path "$HOME/Library" -o -path "$HOME/snap" \
     -o -path "$HOME/factory/outbox" -o -path "$HOME/factory/media" -o -path "$HOME/Applications" \
     -o -path "$HOME/google-cloud-sdk" \) -prune -o \
  -type f \( -name '*.py' -o -name '*.sh' -o -name '*.js' -o -name '*.ts' -o -name '*.css' -o -name '*.html' \) \
  -print 2>/dev/null
