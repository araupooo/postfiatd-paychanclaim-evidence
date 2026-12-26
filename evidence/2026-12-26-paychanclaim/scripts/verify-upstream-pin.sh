#!/usr/bin/env bash
# Anchors-only check: this script verifies that the pinned upstream commit
# exists and that the source anchors cited in REPORT.md are present at that
# commit. It does not build or execute upstream code and does not verify
# behaviour beyond the presence of those anchors.
set -euo pipefail

PIN="0085a1ff885d6a446369cf73a4430f75af22be55"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git init -q "$WORK/repo"
git -C "$WORK/repo" remote add origin https://github.com/postfiatorg/postfiatd.git
git -C "$WORK/repo" fetch -q --depth 1 origin "$PIN"
git -C "$WORK/repo" checkout -q FETCH_HEAD

HEAD="$(git -C "$WORK/repo" rev-parse HEAD)"
if [ "$HEAD" != "$PIN" ]; then
  echo "PIN MISMATCH: HEAD=$HEAD expected=$PIN" >&2
  exit 1
fi
echo "PIN VERIFIED: $PIN"

cd "$WORK/repo"
grep -n "PayChanClaim::checkExtraFeatures" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "PayChanClaim::getFlagsMask" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "PayChanClaim::preflight" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "PayChanClaim::preclaim" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "PayChanClaim::doApply" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "closeChannel(" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "tecUNFUNDED_PAYMENT" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "temBAD_SIGNER" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "verifyDepositPreauth" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "credentials::checkFields" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "serializePayChanAuthorization" src/xrpld/app/tx/detail/PayChan.cpp
grep -n "ttPAYCHAN_CLAIM, 15" include/xrpl/protocol/detail/transactions.macro
grep -n "sfChannel, soeREQUIRED" include/xrpl/protocol/detail/transactions.macro
grep -n "using PaymentChannelClaim = PayChanClaim" src/xrpld/app/tx/detail/PayChan.h
grep -n "ltPAYCHAN, 0x0078" include/xrpl/protocol/detail/ledger_entries.macro
grep -n "sfChannel,                  UINT256,   22" include/xrpl/protocol/detail/sfields.macro
grep -n "tfRenew                            = 0x00010000" include/xrpl/protocol/TxFlags.h
grep -n "tfPayChanClaimMask" include/xrpl/protocol/TxFlags.h

echo "UPSTREAM PIN CHECK PASS"
