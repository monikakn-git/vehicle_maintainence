# Helper script to run node and pnpm with correct PATH
$NODE_DIR = "C:\Users\hp\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin"
$PNPM_DIR = "C:\Users\hp\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\pnpm\bin"
$env:PATH = "$NODE_DIR;$PNPM_DIR;$env:PATH"
$NODE_EXE = "$NODE_DIR\node.exe"
$PNPM_SCRIPT = "$PNPM_DIR\pnpm.cjs"
& $NODE_EXE $PNPM_SCRIPT $args
