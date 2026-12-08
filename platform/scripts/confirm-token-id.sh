#!/usr/bin/env bash
# Reads the id Cloudflare gives a gateway token, for the key record's
# `provider_id` and the library's GATEWAY_TOKEN_IDENTIFIERS
# (docs/key-rotation.md, "Everything to replace at go-live"; R-039). Run by
# the `confirm` workflow's `production-token-id` job, with the production
# CLOUDFLARE_GATEWAY_TOKEN alone, at the owner's word. Development's id is
# printed by confirm.sh's own token checks.
#
# One request, Cloudflare's token-verify call, which only reads. The token
# reaches curl through a header file only this user can read, never a
# command line. Only the answer's status, success flag, token status and id
# are printed; the id is not secret.
set -u

command -v curl >/dev/null || { echo "confirm-token-id: curl is not installed" >&2; exit 2; }
command -v jq >/dev/null || { echo "confirm-token-id: jq is not installed" >&2; exit 2; }
if [ -z "${CLOUDFLARE_GATEWAY_TOKEN:-}" ]; then
	echo "confirm-token-id: CLOUDFLARE_GATEWAY_TOKEN is not set" >&2
	exit 2
fi

umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
printf 'Authorization: Bearer %s\n' "$CLOUDFLARE_GATEWAY_TOKEN" >"$work/auth"

code=$(curl -sS -o "$work/answer" -w '%{http_code}' --max-time 30 -H @"$work/auth" \
	"${CONFIRM_TOKEN_VERIFY_URL:-https://api.cloudflare.com/client/v4/user/tokens/verify}" 2>/dev/null) || code="curl-failed"
printf 'token verify: HTTP %s\n' "$code"
jq -r '"success: \(.success)\nstatus: \(.result.status // "none")\nprovider_id: \(.result.id // "none")"' "$work/answer" 2>/dev/null ||
	echo "the answer was not JSON"
id=$(jq -r '.result.id // ""' "$work/answer" 2>/dev/null)
case "$id" in
[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]) exit 0 ;;
*)
	echo "confirm-token-id: no 32-character id in the answer" >&2
	exit 1
	;;
esac
