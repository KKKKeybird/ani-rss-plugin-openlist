#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
output=${1:-/tmp/ani-rss-plugin-openlist.jar}
build=$(mktemp -d /tmp/ani-openlist.XXXXXXXX)
trap 'rm -rf "$build"' EXIT
fetch() {
    local file=$1 url=$2 digest=$3
    if [[ ! -f "$file" ]]; then
        curl --retry 3 -fsSL "$url" -o "$file"
    fi
    echo "$digest  $file" | shasum -a 256 -c -
}
host=${ANI_JAR:-$build/ani-rss.jar}
lombok=${LOMBOK_JAR:-$build/lombok.jar}
fetch "$host" https://github.com/wushuo894/ani-rss/releases/download/v4.0.2/ani-rss.jar \
    c00d446537e6ea5aa13fb3d1025acf83b386fcd161268dabf57a75faf8933e66
fetch "$lombok" https://repo.maven.apache.org/maven2/org/projectlombok/lombok/1.18.48/lombok-1.18.48.jar \
    85477a4655ebb2c074a9099cfb749be454449fee564d4282610df1b85f7c508b
unzip -q "$host" 'BOOT-INF/classes/*' 'BOOT-INF/lib/*' -d "$build"
find src/main/java -name '*.java' > "$build/sources"
javac --release 25 -encoding UTF-8 -processorpath "$lombok" \
    -cp "$build/BOOT-INF/classes:$build/BOOT-INF/lib/*:$lombok" \
    -d "$build/classes" @"$build/sources"
jar --create --date=2026-01-01T00:00:00Z --file "$output" -C "$build/classes" . -C src/main/resources .
