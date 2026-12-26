#!/usr/bin/env python3
"""Synthetic branch model of PayChanClaim (PaymentChannelClaim) at a pin.

This harness is synthetic: it does NOT execute postfiatd, does not build or
link any upstream code, and observes no ledger. It mirrors, in pure Python
(standard library only), the branch order read from the pinned source:
the absent type amendment, checkExtraFeatures (credential IDs need
featureCredentials), getFlagsMask (fix1543 gates tfPayChanClaimMask,
otherwise mask 0 allows any flag bits), own preflight (amounts, the
tfClose/tfRenew exclusion, the optional claim signature, credential field
shape), preclaim (base success without featureCredentials, credential
validity with it), doApply (absent channel, expiry close before the
permission check, the balance payment block, renew, close), and the
closeChannel helper (owner directory, gated recipient directory, refund
of Amount minus Balance, owner count, erase). Amounts are modelled as
(is_xrp, drops) pairs or None. Effect lists record in-function order
before the return code; whether partial effects persist after a tec/tef
return is surrounding apply machinery, flagged in the report. One label
("format_rejected") is a modelling label for a path where the source
produces no TER at all.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF_FULLY_CANONICAL_SIG = 0x80000000
TF_INNER_BATCH_TXN = 0x40000000
TF_UNIVERSAL = TF_FULLY_CANONICAL_SIG | TF_INNER_BATCH_TXN
# The claim flag bits are named tfRenew / tfClose in TxFlags.h; there is
# no tfPayChanRenew / tfPayChanClose name at the pin.
TF_RENEW = 0x00010000
TF_CLOSE = 0x00020000
TF_PAYCHAN_CLAIM_MASK = (~(TF_UNIVERSAL | TF_RENEW | TF_CLOSE)) & 0xFFFFFFFF

MAX_CREDENTIALS = 8

# (field, style): type-specific fields, then common fields.
TX_FIELDS = (
    ("sfChannel", "soeREQUIRED"),
    ("sfAmount", "soeOPTIONAL"),
    ("sfBalance", "soeOPTIONAL"),
    ("sfSignature", "soeOPTIONAL"),
    ("sfPublicKey", "soeOPTIONAL"),
    ("sfCredentialIDs", "soeOPTIONAL"),
    ("sfTransactionType", "soeREQUIRED"),
    ("sfFlags", "soeOPTIONAL"),
    ("sfSourceTag", "soeOPTIONAL"),
    ("sfAccount", "soeREQUIRED"),
    ("sfSequence", "soeREQUIRED"),
    ("sfPreviousTxnID", "soeOPTIONAL"),
    ("sfLastLedgerSequence", "soeOPTIONAL"),
    ("sfAccountTxnID", "soeOPTIONAL"),
    ("sfFee", "soeREQUIRED"),
    ("sfOperationLimit", "soeOPTIONAL"),
    ("sfMemos", "soeOPTIONAL"),
    ("sfSigningPubKey", "soeREQUIRED"),
    ("sfTicketSequence", "soeOPTIONAL"),
    ("sfTxnSignature", "soeOPTIONAL"),
    ("sfSigners", "soeOPTIONAL"),
    ("sfNetworkID", "soeOPTIONAL"),
    ("sfDelegate", "soeOPTIONAL"),
)

ALL_REQUIRED = frozenset(
    name for name, style in TX_FIELDS if style == "soeREQUIRED")


def xrp(drops):
    return (True, drops)


def iou(value):
    return (False, value)


def format_check(present_fields):
    for name, style in TX_FIELDS:
        if style == "soeREQUIRED" and name not in present_fields:
            return "format_rejected"
    return "format_ok"


def gate(amendment=None, enabled=False):
    """invokePreflight feature gate. This type's amendment is uint256{},
    which getTxFeature maps to no feature, so no temDISABLED can fire
    from the type gate itself."""
    if amendment is not None and not enabled:
        return "temDISABLED"
    return "tesSUCCESS"


def check_extra_features(credential_ids=None, feature_credentials=False):
    """PayChanClaim::checkExtraFeatures; invokePreflight maps False to
    temDISABLED."""
    return credential_ids is None or feature_credentials


def flags_mask(fix1543=True):
    """PayChanClaim::getFlagsMask: 0 means allow any flags."""
    return TF_PAYCHAN_CLAIM_MASK if fix1543 else 0


def flag_check(flags, fix1543=True, feature_batch=True):
    if flags & flags_mask(fix1543):
        return "temINVALID_FLAG"
    if flags & TF_INNER_BATCH_TXN and not feature_batch:
        return "temINVALID_FLAG"
    return "tesSUCCESS"


def credentials_check_fields(credential_ids):
    """credentials::checkFields: absent is fine; empty, more than 8, or
    duplicate IDs are temMALFORMED."""
    if credential_ids is None:
        return "tesSUCCESS"
    if not credential_ids or len(credential_ids) > MAX_CREDENTIALS:
        return "temMALFORMED"
    if len(set(credential_ids)) != len(credential_ids):
        return "temMALFORMED"
    return "tesSUCCESS"


def own_preflight(balance=None, amount=None, flags=0, signature=False,
                  pubkey_present=False, pubkey_type_ok=True,
                  sig_valid=True, credential_ids=None):
    """PayChanClaim::preflight in source order. balance/amount are
    (is_xrp, drops) pairs or None."""
    bal = balance
    if bal is not None and (not bal[0] or bal[1] <= 0):
        return "temBAD_AMOUNT"
    amt = amount
    if amt is not None and (not amt[0] or amt[1] <= 0):
        return "temBAD_AMOUNT"
    if bal is not None and amt is not None and bal[1] > amt[1]:
        return "temBAD_AMOUNT"
    if (flags & TF_CLOSE) and (flags & TF_RENEW):
        return "temMALFORMED"
    if signature:
        if not (pubkey_present and bal is not None):
            return "temMALFORMED"
        req_balance = bal[1]
        auth_amt = amt[1] if amt is not None else req_balance
        # Mirrored from source; unreachable after the bal > amt check
        # above, because auth_amt is amt or bal itself.
        if req_balance > auth_amt:
            return "temBAD_AMOUNT"
        if not pubkey_type_ok:
            return "temMALFORMED"
        if not sig_valid:
            return "temBAD_SIGNATURE"
    err = credentials_check_fields(credential_ids)
    if err != "tesSUCCESS":
        return err
    return "tesSUCCESS"


def preclaim(feature_credentials=False, credential_ids=None,
             credentials=None, account="bob"):
    """PayChanClaim::preclaim. Without featureCredentials it returns the
    base Transactor::preclaim, which is tesSUCCESS. With it, only
    credentials::valid runs: each ID must exist, belong to the account,
    and be accepted. credentials maps ID -> (subject, accepted)."""
    if not feature_credentials:
        return "tesSUCCESS"
    if credential_ids is None:
        return "tesSUCCESS"
    if credentials is None:
        credentials = {}
    for cred in credential_ids:
        entry = credentials.get(cred)
        if entry is None:
            return "tecBAD_CREDENTIALS"
        subject, accepted = entry
        if subject != account:
            return "tecBAD_CREDENTIALS"
        if not accepted:
            return "tecBAD_CREDENTIALS"
    return "tesSUCCESS"


def close_channel(chan_amount=1000, chan_balance=200, owner_dir_ok=True,
                  dst_node_present=False, fix_recipient_dir=True,
                  dst_dir_ok=True, src_exists=True):
    """closeChannel helper in source order. Returns (result, effects,
    refund, owner_count_delta, erased)."""
    effects = []
    if not owner_dir_ok:
        return ("tefBAD_LEDGER", tuple(effects), 0, 0, False)
    effects.append("remove_owner_dir")
    if dst_node_present and fix_recipient_dir:
        if not dst_dir_ok:
            return ("tefBAD_LEDGER", tuple(effects), 0, 0, False)
        effects.append("remove_dst_dir")
    if not src_exists:
        return ("tefINTERNAL", tuple(effects), 0, 0, False)
    refund = chan_amount - chan_balance
    effects.append("refund_src")
    effects.append("owner_count_minus_1")
    effects.append("erase_channel")
    return ("tesSUCCESS", tuple(effects), refund, -1, True)


def do_apply(channel_present=True, src="alice", dst="bob", tx="bob",
             chan_amount=1000, chan_balance=200, req_balance=None,
             signature=False, pubkey_match=True, dst_exists=True,
             dst_disallow_xrp=False, deposit_auth=False,
             deposit_result="tesSUCCESS", flags=0, close_time=1000,
             cancel_after=None, expiration=None, settle_delay=100,
             **close_kwargs):
    """PayChanClaim::doApply in source order. Returns (result, effects,
    state). state tracks chan_balance, dst_delta, src_refund,
    owner_count_delta, expiration, erased."""
    state = {
        "chan_amount": chan_amount,
        "chan_balance": chan_balance,
        "dst_delta": 0,
        "src_refund": 0,
        "owner_count_delta": 0,
        "expiration": expiration,
        "erased": False,
    }
    effects = []
    if not channel_present:
        return ("tecNO_TARGET", tuple(effects), state)

    cur_expiration = expiration
    if ((cancel_after is not None and close_time >= cancel_after)
            or (cur_expiration is not None
                and close_time >= cur_expiration)):
        result, close_effects, refund, delta, erased = close_channel(
            chan_amount=chan_amount, chan_balance=chan_balance,
            **close_kwargs)
        state["src_refund"] = refund
        state["owner_count_delta"] = delta
        state["erased"] = erased
        return (result, close_effects, state)

    if tx != src and tx != dst:
        return ("tecNO_PERMISSION", tuple(effects), state)

    if req_balance is not None:
        if tx == dst and not signature:
            return ("temBAD_SIGNATURE", tuple(effects), state)
        if signature and not pubkey_match:
            return ("temBAD_SIGNER", tuple(effects), state)
        if req_balance > chan_amount:
            return ("tecUNFUNDED_PAYMENT", tuple(effects), state)
        if req_balance <= state["chan_balance"]:
            return ("tecUNFUNDED_PAYMENT", tuple(effects), state)
        if not dst_exists:
            return ("tecNO_DST", tuple(effects), state)
        if (not deposit_auth and tx == src and dst_disallow_xrp):
            return ("tecNO_TARGET", tuple(effects), state)
        if deposit_auth and deposit_result != "tesSUCCESS":
            return (deposit_result, tuple(effects), state)
        req_delta = req_balance - state["chan_balance"]
        state["chan_balance"] = req_balance
        effects.append("set_chan_balance")
        state["dst_delta"] += req_delta
        effects.append("credit_dst_delta")
        # chan_amount and the src account balance are untouched here:
        # the funds were sequestered at channel creation.

    if flags & TF_RENEW:
        if src != tx:
            return ("tecNO_PERMISSION", tuple(effects), state)
        state["expiration"] = None
        effects.append("clear_expiration")

    if flags & TF_CLOSE:
        if dst == tx or state["chan_balance"] == chan_amount:
            result, close_effects, refund, delta, erased = close_channel(
                chan_amount=chan_amount,
                chan_balance=state["chan_balance"], **close_kwargs)
            state["src_refund"] = refund
            state["owner_count_delta"] = delta
            state["erased"] = erased
            return (result, tuple(effects) + close_effects, state)
        settle_expiration = close_time + settle_delay
        if cur_expiration is None or cur_expiration > settle_expiration:
            state["expiration"] = settle_expiration
            effects.append("set_expiration_settle")

    return ("tesSUCCESS", tuple(effects), state)


def apply_flow(present_fields=None, flags=0, fix1543=True,
               feature_batch=True, feature_credentials=False,
               balance=None, amount=None, signature=False,
               pubkey_present=False, pubkey_type_ok=True, sig_valid=True,
               credential_ids=None, credentials=None,
               generic_preclaim="tesSUCCESS", **apply_kwargs):
    """Full modelled order: format, type gate, checkExtraFeatures,
    generic flag checks, own preflight, generic preclaim passthrough,
    own preclaim, doApply."""
    if present_fields is None:
        present_fields = ALL_REQUIRED
    if format_check(present_fields) != "format_ok":
        return ("format_rejected", (), None)
    result = gate()
    if result != "tesSUCCESS":
        return (result, (), None)
    if not check_extra_features(credential_ids, feature_credentials):
        return ("temDISABLED", (), None)
    result = flag_check(flags, fix1543, feature_batch)
    if result != "tesSUCCESS":
        return (result, (), None)
    result = own_preflight(balance, amount, flags, signature,
                           pubkey_present, pubkey_type_ok, sig_valid,
                           credential_ids)
    if result != "tesSUCCESS":
        return (result, (), None)
    if generic_preclaim != "tesSUCCESS":
        return (generic_preclaim, (), None)
    tx_account = apply_kwargs.get("tx", "bob")
    result = preclaim(feature_credentials, credential_ids, credentials,
                      account=tx_account)
    if result != "tesSUCCESS":
        return (result, (), None)
    # doApply reads sfBalance / sfSignature from the transaction.
    if "req_balance" not in apply_kwargs and balance is not None:
        apply_kwargs["req_balance"] = balance[1]
    if "signature" not in apply_kwargs:
        apply_kwargs["signature"] = signature
    if "flags" not in apply_kwargs:
        apply_kwargs["flags"] = flags
    return do_apply(**apply_kwargs)


def check(name, detail, condition):
    return {"case": name, "detail": detail, "pass": bool(condition)}


def run_cases():
    cases = []
    add = cases.append

    # Format, gates, flags.
    add(check("format_required_fields_present",
              "sfChannel plus common required fields present: format ok",
              format_check(ALL_REQUIRED) == "format_ok"))
    add(check("format_missing_channel_rejected",
              "sfChannel absent: construction rejects, no TER",
              format_check(ALL_REQUIRED - {"sfChannel"})
              == "format_rejected"))
    add(check("format_missing_common_required_rejected",
              "sfAccount or sfFee absent: construction rejects, no TER",
              format_check(ALL_REQUIRED - {"sfAccount"})
              == "format_rejected"
              and format_check(ALL_REQUIRED - {"sfFee"})
              == "format_rejected"))
    add(check("format_optional_fields_absent_ok",
              "sfAmount/sfBalance/sfSignature/sfPublicKey/"
              "sfCredentialIDs and common optionals absent: format ok",
              format_check(ALL_REQUIRED) == "format_ok"
              and all(style != "soeREQUIRED" or name in ALL_REQUIRED
                      for name, style in TX_FIELDS)))
    add(check("gate_no_amendment_never_disabled",
              "amendment uint256{} maps to no feature: type gate passes "
              "regardless of enabled state",
              gate() == "tesSUCCESS" and gate(enabled=True)
              == "tesSUCCESS"))
    add(check("gate_extra_no_credentials_passes_without_feature",
              "no sfCredentialIDs: checkExtraFeatures true even with "
              "featureCredentials off",
              check_extra_features(None, False) is True))
    add(check("gate_extra_credentials_without_feature_disabled",
              "sfCredentialIDs present, featureCredentials off: "
              "checkExtraFeatures false -> temDISABLED in flow",
              check_extra_features(["c1"], False) is False
              and apply_flow(credential_ids=["c1"])[0]
              == "temDISABLED"))
    add(check("gate_extra_credentials_with_feature_passes",
              "sfCredentialIDs present, featureCredentials on: "
              "checkExtraFeatures true",
              check_extra_features(["c1"], True) is True))
    add(check("flags_close_renew_universal_pass_fix1543",
              "tfClose, tfRenew, and both universal bits pass "
              "tfPayChanClaimMask with fix1543 on (close+renew together "
              "is a preflight matter, not a mask matter)",
              flag_check(TF_CLOSE) == "tesSUCCESS"
              and flag_check(TF_RENEW) == "tesSUCCESS"
              and flag_check(TF_UNIVERSAL | TF_CLOSE) == "tesSUCCESS"
              and flag_check(TF_CLOSE | TF_RENEW) == "tesSUCCESS"))
    add(check("flags_low_bit_invalid_fix1543",
              "flags=0x00000001, 0x00040000, 0xFFFFFFFF with fix1543 "
              "on -> temINVALID_FLAG",
              flag_check(0x00000001) == "temINVALID_FLAG"
              and flag_check(0x00040000) == "temINVALID_FLAG"
              and flag_check(0xFFFFFFFF) == "temINVALID_FLAG"))
    add(check("flags_any_bit_allowed_without_fix1543",
              "fix1543 off: mask is 0, any flag bits pass the mask "
              "check, including 0xFFFFFFFF",
              flags_mask(False) == 0
              and flag_check(0xFFFFFFFF, fix1543=False,
                             feature_batch=True) == "tesSUCCESS"))
    add(check("flags_inner_batch_without_batch_feature_invalid",
              "tfInnerBatchTxn with featureBatch off -> "
              "temINVALID_FLAG, with or without fix1543",
              flag_check(TF_INNER_BATCH_TXN, feature_batch=False)
              == "temINVALID_FLAG"
              and flag_check(TF_INNER_BATCH_TXN, fix1543=False,
                             feature_batch=False) == "temINVALID_FLAG"))

    # Own preflight.
    add(check("preflight_balance_zero_bad_amount",
              "sfBalance of zero XRP -> temBAD_AMOUNT; negative too",
              own_preflight(balance=xrp(0)) == "temBAD_AMOUNT"
              and own_preflight(balance=xrp(-5)) == "temBAD_AMOUNT"))
    add(check("preflight_balance_nonxrp_bad_amount",
              "sfBalance in a non-XRP amount -> temBAD_AMOUNT",
              own_preflight(balance=iou(500)) == "temBAD_AMOUNT"))
    add(check("preflight_amount_zero_or_nonxrp_bad_amount",
              "sfAmount zero or non-XRP -> temBAD_AMOUNT",
              own_preflight(amount=xrp(0)) == "temBAD_AMOUNT"
              and own_preflight(amount=iou(500)) == "temBAD_AMOUNT"))
    add(check("preflight_balance_above_amount_bad_amount",
              "sfBalance 600 above sfAmount 500, no signature -> "
              "temBAD_AMOUNT before any signature logic",
              own_preflight(balance=xrp(600), amount=xrp(500))
              == "temBAD_AMOUNT"))
    add(check("preflight_balance_equal_or_below_amount_passes",
              "sfBalance equal to or below sfAmount passes; either "
              "field alone passes",
              own_preflight(balance=xrp(500), amount=xrp(500))
              == "tesSUCCESS"
              and own_preflight(balance=xrp(400), amount=xrp(500))
              == "tesSUCCESS"
              and own_preflight(balance=xrp(500)) == "tesSUCCESS"
              and own_preflight(amount=xrp(500)) == "tesSUCCESS"
              and own_preflight() == "tesSUCCESS"))
    add(check("preflight_close_and_renew_malformed",
              "tfClose and tfRenew together -> temMALFORMED; either "
              "alone passes",
              own_preflight(flags=TF_CLOSE | TF_RENEW)
              == "temMALFORMED"
              and own_preflight(flags=TF_CLOSE) == "tesSUCCESS"
              and own_preflight(flags=TF_RENEW) == "tesSUCCESS"))
    add(check("preflight_sig_without_pubkey_malformed",
              "sfSignature without sfPublicKey -> temMALFORMED",
              own_preflight(balance=xrp(500), signature=True,
                            pubkey_present=False) == "temMALFORMED"))
    add(check("preflight_sig_without_balance_malformed",
              "sfSignature without sfBalance -> temMALFORMED, even "
              "with sfAmount and sfPublicKey present",
              own_preflight(amount=xrp(500), signature=True,
                            pubkey_present=True) == "temMALFORMED"))
    add(check("preflight_sig_bad_pubkey_type_malformed",
              "sfSignature with an unrecognised public key type -> "
              "temMALFORMED",
              own_preflight(balance=xrp(500), signature=True,
                            pubkey_present=True, pubkey_type_ok=False)
              == "temMALFORMED"))
    add(check("preflight_sig_invalid_bad_signature",
              "signature fails canonical verification over channel "
              "key and authorized amount -> temBAD_SIGNATURE",
              own_preflight(balance=xrp(500), signature=True,
                            pubkey_present=True, sig_valid=False)
              == "temBAD_SIGNATURE"))
    add(check("preflight_sig_valid_passes_amount_defaults",
              "valid signature passes with sfAmount as the authorized "
              "amount, and with sfAmount absent (authorized amount "
              "defaults to sfBalance)",
              own_preflight(balance=xrp(500), amount=xrp(800),
                            signature=True, pubkey_present=True)
              == "tesSUCCESS"
              and own_preflight(balance=xrp(500), signature=True,
                                pubkey_present=True) == "tesSUCCESS"))
    add(check("preflight_credentials_field_shape_malformed",
              "credential IDs empty, duplicated, or more than 8 -> "
              "temMALFORMED; 8 distinct IDs pass checkFields",
              own_preflight(credential_ids=[]) == "temMALFORMED"
              and own_preflight(credential_ids=["a", "a"])
              == "temMALFORMED"
              and own_preflight(
                  credential_ids=[str(i) for i in range(9)])
              == "temMALFORMED"
              and own_preflight(
                  credential_ids=[str(i) for i in range(8)])
              == "tesSUCCESS"))

    # Preclaim: credentials only.
    add(check("preclaim_no_feature_base_success",
              "featureCredentials off: base preclaim tesSUCCESS, "
              "credential state not consulted",
              preclaim(feature_credentials=False) == "tesSUCCESS"
              and preclaim(feature_credentials=False,
                           credential_ids=["missing"]) == "tesSUCCESS"))
    add(check("preclaim_feature_no_credentials_success",
              "featureCredentials on, no sfCredentialIDs: tesSUCCESS",
              preclaim(feature_credentials=True) == "tesSUCCESS"))
    add(check("preclaim_credential_missing_bad_credentials",
              "credential ID not in ledger -> tecBAD_CREDENTIALS",
              preclaim(True, ["c1"], {}) == "tecBAD_CREDENTIALS"))
    add(check("preclaim_credential_wrong_subject_bad_credentials",
              "credential subject is not the transaction account -> "
              "tecBAD_CREDENTIALS",
              preclaim(True, ["c1"], {"c1": ("alice", True)},
                       account="bob") == "tecBAD_CREDENTIALS"))
    add(check("preclaim_credential_not_accepted_bad_credentials",
              "credential not accepted (lsfAccepted clear) -> "
              "tecBAD_CREDENTIALS",
              preclaim(True, ["c1"], {"c1": ("bob", False)},
                       account="bob") == "tecBAD_CREDENTIALS"))
    add(check("preclaim_credential_valid_success",
              "existing, own, accepted credentials pass; a later bad "
              "ID still fails the whole check",
              preclaim(True, ["c1", "c2"],
                       {"c1": ("bob", True), "c2": ("bob", True)},
                       account="bob") == "tesSUCCESS"
              and preclaim(True, ["c1", "c2"],
                           {"c1": ("bob", True)},
                           account="bob") == "tecBAD_CREDENTIALS"))

    # doApply: absent channel, expiry close, permission, no-ops.
    add(check("apply_no_channel_tec_no_target",
              "no ltPAYCHAN entry at sfChannel -> tecNO_TARGET, no "
              "effects (not tecNO_ENTRY)",
              do_apply(channel_present=False)[0] == "tecNO_TARGET"
              and do_apply(channel_present=False)[1] == ()))
    add(check("apply_cancelafter_reached_closes_before_permission",
              "closeTime == sfCancelAfter: channel closes and refunds "
              "Amount-Balance even for a third-party caller, before "
              "the permission check",
              do_apply(tx="carol", cancel_after=1000, close_time=1000)
              [0] == "tesSUCCESS"
              and do_apply(tx="carol", cancel_after=1000,
                           close_time=1000)[2]["src_refund"] == 800
              and do_apply(tx="carol", cancel_after=1000,
                           close_time=1000)[2]["erased"] is True))
    add(check("apply_expiration_reached_closes",
              "closeTime == sfExpiration: channel closes with refund "
              "800 and owner count -1",
              do_apply(expiration=1000, close_time=1000)[0]
              == "tesSUCCESS"
              and do_apply(expiration=1000, close_time=1000)[2]
              ["owner_count_delta"] == -1))
    add(check("apply_before_expiry_no_close",
              "closeTime one second before sfExpiration and "
              "sfCancelAfter: no close, plain no-op success",
              do_apply(expiration=1001, cancel_after=1001,
                       close_time=1000)[:2] == ("tesSUCCESS", ())))
    add(check("apply_third_party_no_permission",
              "caller neither src nor dst, channel live -> "
              "tecNO_PERMISSION, no effects",
              do_apply(tx="carol")[:2]
              == ("tecNO_PERMISSION", ())))
    add(check("apply_no_balance_no_flags_src_success_noop",
              "src caller, no sfBalance, no flags: tesSUCCESS no-op",
              do_apply(tx="alice")[:2] == ("tesSUCCESS", ())))
    add(check("apply_no_balance_no_flags_dst_success_noop",
              "dst caller, no sfBalance, no flags: tesSUCCESS no-op",
              do_apply(tx="bob")[:2] == ("tesSUCCESS", ())))
    add(check("apply_amount_without_balance_no_payment",
              "sfAmount alone never pays in doApply: only sfBalance "
              "opens the payment block",
              do_apply(tx="bob", req_balance=None)[:2]
              == ("tesSUCCESS", ())))

    # doApply: the balance payment block.
    add(check("apply_dst_claim_without_signature_bad_signature",
              "dst claims sfBalance without sfSignature -> "
              "temBAD_SIGNATURE",
              do_apply(tx="bob", req_balance=500, signature=False)[0]
              == "temBAD_SIGNATURE"))
    add(check("apply_src_claim_without_signature_pays",
              "src claims sfBalance without sfSignature: pays, no "
              "signature needed from the owner",
              do_apply(tx="alice", req_balance=500, signature=False)
              [0] == "tesSUCCESS"
              and do_apply(tx="alice", req_balance=500)[2]
              ["dst_delta"] == 300))
    add(check("apply_signature_pubkey_mismatch_bad_signer",
              "sfPublicKey differs from the channel sfPublicKey -> "
              "temBAD_SIGNER, for dst and src callers alike",
              do_apply(tx="bob", req_balance=500, signature=True,
                       pubkey_match=False)[0] == "temBAD_SIGNER"
              and do_apply(tx="alice", req_balance=500,
                           signature=True, pubkey_match=False)[0]
              == "temBAD_SIGNER"))
    add(check("apply_req_above_chan_funds_unfunded_payment",
              "requested balance 1001 above channel Amount 1000 -> "
              "tecUNFUNDED_PAYMENT",
              do_apply(tx="alice", req_balance=1001)[0]
              == "tecUNFUNDED_PAYMENT"))
    add(check("apply_req_equal_chan_balance_unfunded_payment",
              "requested balance equal to channel Balance 200: "
              "nothing requested -> tecUNFUNDED_PAYMENT",
              do_apply(tx="alice", req_balance=200)[0]
              == "tecUNFUNDED_PAYMENT"))
    add(check("apply_req_below_chan_balance_unfunded_payment",
              "requested balance below channel Balance -> "
              "tecUNFUNDED_PAYMENT; Balance never moves backwards",
              do_apply(tx="alice", req_balance=100)[0]
              == "tecUNFUNDED_PAYMENT"))
    add(check("apply_dst_account_absent_tec_no_dst",
              "destination account entry absent at payment time -> "
              "tecNO_DST",
              do_apply(tx="alice", req_balance=500,
                       dst_exists=False)[0] == "tecNO_DST"))
    add(check("apply_src_claim_disallow_xrp_tec_no_target",
              "featureDepositAuth off, src-initiated claim, dst has "
              "lsfDisallowXRP -> tecNO_TARGET",
              do_apply(tx="alice", req_balance=500,
                       dst_disallow_xrp=True,
                       deposit_auth=False)[0] == "tecNO_TARGET"))
    add(check("apply_dst_claim_disallow_xrp_still_pays",
              "featureDepositAuth off, dst-initiated claim with "
              "signature, dst has lsfDisallowXRP: the check only "
              "fires for src-initiated claims, payment proceeds",
              do_apply(tx="bob", req_balance=500, signature=True,
                       dst_disallow_xrp=True, deposit_auth=False)[0]
              == "tesSUCCESS"))
    add(check("apply_deposit_auth_failure_passthrough",
              "featureDepositAuth on: verifyDepositPreauth result "
              "propagates (tecNO_PERMISSION / tecEXPIRED modelled)",
              do_apply(tx="alice", req_balance=500, deposit_auth=True,
                       deposit_result="tecNO_PERMISSION")[0]
              == "tecNO_PERMISSION"
              and do_apply(tx="alice", req_balance=500,
                           deposit_auth=True,
                           deposit_result="tecEXPIRED")[0]
              == "tecEXPIRED"
              and do_apply(tx="alice", req_balance=500,
                           deposit_auth=True,
                           dst_disallow_xrp=True)[0] == "tesSUCCESS"))
    add(check("apply_successful_claim_delta_only",
              "Amount 1000, Balance 200 -> 500: dst credited exactly "
              "the 300 delta, Amount unchanged, no owner-count or "
              "refund effect, channel stays open",
              do_apply(tx="bob", req_balance=500, signature=True)[2]
              == {"chan_amount": 1000, "chan_balance": 500,
                  "dst_delta": 300, "src_refund": 0,
                  "owner_count_delta": 0, "expiration": None,
                  "erased": False}))

    # Renew, close, and their composition with payment.
    add(check("renew_by_src_clears_expiration",
              "tfRenew by src clears sfExpiration, channel stays "
              "open, no payment",
              do_apply(tx="alice", flags=TF_RENEW,
                       expiration=5000)[0] == "tesSUCCESS"
              and do_apply(tx="alice", flags=TF_RENEW,
                           expiration=5000)[2]["expiration"] is None
              and do_apply(tx="alice", flags=TF_RENEW,
                           expiration=5000)[1]
              == ("clear_expiration",)))
    add(check("renew_by_dst_no_permission",
              "tfRenew by dst -> tecNO_PERMISSION, expiration kept",
              do_apply(tx="bob", flags=TF_RENEW, expiration=5000)[0]
              == "tecNO_PERMISSION"
              and do_apply(tx="bob", flags=TF_RENEW,
                           expiration=5000)[2]["expiration"] == 5000))
    add(check("close_by_dst_immediate_refund_erase",
              "tfClose by dst closes immediately: owner dir removed, "
              "refund 800 to src, owner count -1, erase last",
              do_apply(tx="bob", flags=TF_CLOSE)[1]
              == ("remove_owner_dir", "refund_src",
                  "owner_count_minus_1", "erase_channel")
              and do_apply(tx="bob", flags=TF_CLOSE)[2]
              ["src_refund"] == 800))
    add(check("close_by_src_dry_immediate_zero_refund",
              "tfClose by src with Balance == Amount closes "
              "immediately with zero refund",
              do_apply(tx="alice", flags=TF_CLOSE,
                       chan_balance=1000)[2]["erased"] is True
              and do_apply(tx="alice", flags=TF_CLOSE,
                           chan_balance=1000)[2]["src_refund"] == 0))
    add(check("close_by_src_not_dry_sets_settle_expiration",
              "tfClose by src, not dry, no expiration: sfExpiration "
              "set to closeTime + sfSettleDelay, channel stays open",
              do_apply(tx="alice", flags=TF_CLOSE, close_time=1000,
                       settle_delay=100)[2]["expiration"] == 1100
              and do_apply(tx="alice", flags=TF_CLOSE,
                           close_time=1000)[2]["erased"] is False))
    add(check("close_by_src_expiration_only_moves_earlier",
              "tfClose by src keeps an earlier existing expiration, "
              "and lowers a later one to closeTime + sfSettleDelay",
              do_apply(tx="alice", flags=TF_CLOSE, close_time=1000,
                       settle_delay=100, expiration=1050)[2]
              ["expiration"] == 1050
              and do_apply(tx="alice", flags=TF_CLOSE,
                           close_time=1000, settle_delay=100,
                           expiration=2000)[2]["expiration"] == 1100))
    add(check("claim_then_close_dst_pays_then_refunds_rest",
              "dst claims Balance 500 with tfClose: dst credited 300 "
              "first, then close refunds the remaining 500 to src",
              do_apply(tx="bob", req_balance=500, signature=True,
                       flags=TF_CLOSE)[2]["dst_delta"] == 300
              and do_apply(tx="bob", req_balance=500,
                           signature=True, flags=TF_CLOSE)[2]
              ["src_refund"] == 500
              and do_apply(tx="bob", req_balance=500,
                           signature=True, flags=TF_CLOSE)[1][-1]
              == "erase_channel"))
    add(check("claim_then_renew_dst_tec_after_payment_block",
              "dst claims then tfRenew: payment block runs first, "
              "renew then returns tecNO_PERMISSION in-function "
              "(persistence is apply-machinery, see report)",
              do_apply(tx="bob", req_balance=500, signature=True,
                       flags=TF_RENEW)[0] == "tecNO_PERMISSION"
              and do_apply(tx="bob", req_balance=500,
                           signature=True, flags=TF_RENEW)[1]
              == ("set_chan_balance", "credit_dst_delta")))

    # closeChannel helper failures and gating.
    add(check("close_helper_failures_and_recipient_dir_gate",
              "owner-dir failure tefBAD_LEDGER with no effects; "
              "recipient-dir removal only when sfDestinationNode "
              "present and fixPayChanRecipientOwnerDir on, its "
              "failure tefBAD_LEDGER after the owner effect; src "
              "account absent tefINTERNAL; no failure erases",
              close_channel(owner_dir_ok=False)
              == ("tefBAD_LEDGER", (), 0, 0, False)
              and close_channel(dst_node_present=True,
                                fix_recipient_dir=False)[1]
              == ("remove_owner_dir", "refund_src",
                  "owner_count_minus_1", "erase_channel")
              and close_channel(dst_node_present=True,
                                dst_dir_ok=False)
              == ("tefBAD_LEDGER", ("remove_owner_dir",), 0, 0,
                  False)
              and close_channel(src_exists=False)[0]
              == "tefINTERNAL"
              and close_channel(dst_node_present=True)[1][1]
              == "remove_dst_dir"))

    # Full flow ordering.
    add(check("flow_precedence_chain",
              "format before extra-features before flags before own "
              "preflight before generic preclaim before credential "
              "preclaim before doApply",
              apply_flow(present_fields=ALL_REQUIRED - {"sfChannel"},
                         credential_ids=["c1"])[0]
              == "format_rejected"
              and apply_flow(credential_ids=["c1"], flags=1)[0]
              == "temDISABLED"
              and apply_flow(flags=1, balance=xrp(0))[0]
              == "temINVALID_FLAG"
              and apply_flow(balance=xrp(0),
                             generic_preclaim="terPRE_SEQ")[0]
              == "temBAD_AMOUNT"
              and apply_flow(generic_preclaim="terPRE_SEQ",
                             feature_credentials=True,
                             credential_ids=["c1"], credentials={})[0]
              == "terPRE_SEQ"
              and apply_flow(feature_credentials=True,
                             credential_ids=["c1"], credentials={},
                             channel_present=False)[0]
              == "tecBAD_CREDENTIALS"))
    add(check("flow_full_success_claim_and_close",
              "valid format, flags, signature preflight, preclaim, "
              "dst claim with tfClose: tesSUCCESS, dst +300, refund "
              "500, erase last",
              apply_flow(balance=xrp(500), amount=xrp(800),
                         signature=True, pubkey_present=True,
                         flags=TF_CLOSE, tx="bob")[0] == "tesSUCCESS"
              and apply_flow(balance=xrp(500), amount=xrp(800),
                             signature=True, pubkey_present=True,
                             flags=TF_CLOSE, tx="bob")[2]
              ["dst_delta"] == 300
              and apply_flow(balance=xrp(500), amount=xrp(800),
                             signature=True, pubkey_present=True,
                             flags=TF_CLOSE, tx="bob")[1][-1]
              == "erase_channel"))

    return cases


def main():
    results = run_cases()
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    compact = json.dumps(results, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    payload = {
        "pin": PIN,
        "passed": passed,
        "total": total,
        "overall_pass": passed == total,
        "digest": digest,
        "cases": results,
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    if passed == total:
        sys.stderr.write(
            "HARNESS PASS: %d/%d cases passed\n" % (passed, total))
    else:
        sys.stderr.write(
            "HARNESS FAIL: %d/%d cases passed\n" % (passed, total))
    sys.stderr.write("digest: %s\n" % digest)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
