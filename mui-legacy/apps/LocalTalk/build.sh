#!/bin/bash
set -eu
cd "$(dirname "$0")"
bt=${BUILD_TOOLS:-$ANDROID_HOME/build-tools/34.0.0}
jar=${ANDROID_JAR:-$ANDROID_HOME/platforms/android-17/android.jar}
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir -p "$out/classes" build
"$bt/aapt" package -f -M AndroidManifest.xml -S res -A assets -I "$jar" -J "$out" -F "$out/app.apk"
compiler=(javac)
if [[ -n ${ECJ:-} ]]; then compiler=(java -jar "$ECJ" -proc:none); fi
"${compiler[@]}" -source 8 -target 8 -encoding UTF-8 -bootclasspath "$jar:$bt/core-lambda-stubs.jar" -d "$out/classes" src/org/mapl/localtalk/*.java "$out/R.java"
"$bt/d8" --min-api 17 --lib "$jar" --output "$out" "$out"/classes/org/mapl/localtalk/*.class
(cd "$out" && "$bt/aapt" add app.apk classes.dex)
"$bt/zipalign" -f 4 "$out/app.apk" "$out/aligned.apk"
if [[ ! -f debug.keystore ]]; then
    keytool -genkeypair -keystore debug.keystore -storepass android -keypass android -alias debug -keyalg RSA -validity 10000 -dname CN=LocaltalkDebug
fi
"$bt/apksigner" sign --ks debug.keystore --ks-pass pass:android --v1-signing-enabled true --out build/localtalk.apk "$out/aligned.apk"
"$bt/apksigner" verify --verbose --min-sdk-version 17 build/localtalk.apk
