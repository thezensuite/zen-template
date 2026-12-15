#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
exec dist/StarterZen.app/Contents/MacOS/StarterZen --smoke
