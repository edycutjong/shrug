set -u
export PATH=/root/.local/bin:/opt/meko/bin:$PATH
{ apt-get update -qq && apt-get install -y -qq curl ca-certificates procps; } > /tmp/apt.log 2>&1 || tail -3 /tmp/apt.log
curl -fsSL https://claude.ai/install.sh -o /tmp/i.sh && bash /tmp/i.sh > /tmp/i.log 2>&1 || tail -3 /tmp/i.log
say() { echo; echo "\$ $*"; "$@" 2>&1; }
say claude --version
say meko --version
(meko start > /tmp/start.log 2>&1 || (meko serve > /tmp/serve.log 2>&1 &)); sleep 6
say meko status
say meko agent list
say claude mcp list
say meko agent connect claude
say meko agent list
say claude mcp list
say meko agent disconnect claude
say claude mcp list
