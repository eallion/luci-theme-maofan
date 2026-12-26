#!/bin/sh
# Decode MAOFAN_APK_SIGN_KEY (base64 PEM, EC secp521r1) into a temporary
# private key, derive its public key, and export both paths for the build.
set -eu

if [ -z "${APK_SIGN_KEY_B64:-}" ]; then
	printf '::error::MAOFAN_APK_SIGN_KEY is not configured; refusing to build unsigned APKs.\n'
	exit 1
fi

key="${RUNNER_TEMP:?}/maofan-apk-sign.pem"
keys_dir="${RUNNER_TEMP:?}/apk-keys"
pub="${keys_dir}/maofan-apk.pub"

(umask 077 && printf '%s' "$APK_SIGN_KEY_B64" | base64 -d > "$key")
chmod 600 "$key"

curve="$(openssl pkey -in "$key" -text -noout | sed -n 's/^ASN1 OID: //p' | head -n 1)"
if [ "$curve" != "secp521r1" ]; then
	printf '::error::MAOFAN_APK_SIGN_KEY must be an EC P-521 (secp521r1) private key, got: %s\n' "${curve:-unknown}"
	exit 1
fi

mkdir -p "$keys_dir"
openssl pkey -in "$key" -pubout -out "$pub"

{
	printf 'APK_SIGN_KEY=%s\n' "$key"
	printf 'APK_PUB_KEY=%s\n' "$pub"
} >> "${GITHUB_ENV:?}"
printf 'APK signing key: EC secp521r1\n'
