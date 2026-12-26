# Claim index — PayChanClaim

Pinned upstream commit `0085a1ff885d6a446369cf73a4430f75af22be55`. One row per harness case in `harness/model.py`, in harness order. The harness is synthetic and does not execute postfiatd.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| C1 | `include/xrpl/protocol/detail/transactions.macro:231,235-242; src/libxrpl/protocol/TxFormats.cpp:32-50`; `format_required_fields_present` | format ok | verified |
| C2 | `include/xrpl/protocol/detail/transactions.macro:236; src/libxrpl/protocol/STTx.cpp:90-94`; `format_missing_channel_rejected` | format_rejected (modelling label, no TER) | verified |
| C3 | `src/libxrpl/protocol/TxFormats.cpp:36,41; src/libxrpl/protocol/STTx.cpp:90-94`; `format_missing_common_required_rejected` | format_rejected (modelling label, no TER) | verified |
| C4 | `include/xrpl/protocol/detail/transactions.macro:237-241; src/libxrpl/protocol/TxFormats.cpp:32-50`; `format_optional_fields_absent_ok` | format ok | verified |
| C5 | `include/xrpl/protocol/detail/transactions.macro:233; src/libxrpl/protocol/Permissions.cpp:158-160; src/xrpld/app/tx/detail/Transactor.h:416-420`; `gate_no_amendment_never_disabled` | tesSUCCESS, no temDISABLED | verified |
| C6 | `src/xrpld/app/tx/detail/PayChan.cpp:429-434`; `gate_extra_no_credentials_passes_without_feature` | true | verified |
| C7 | `src/xrpld/app/tx/detail/PayChan.cpp:429-434; src/xrpld/app/tx/detail/Transactor.h:422-423`; `gate_extra_credentials_without_feature_disabled` | temDISABLED | verified |
| C8 | `src/xrpld/app/tx/detail/PayChan.cpp:429-434`; `gate_extra_credentials_with_feature_passes` | true | verified |
| C9 | `include/xrpl/protocol/TxFlags.h:134-136; src/xrpld/app/tx/detail/PayChan.cpp:436-441`; `flags_close_renew_universal_pass_fix1543` | tesSUCCESS | verified |
| C10 | `include/xrpl/protocol/TxFlags.h:134-136; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_low_bit_invalid_fix1543` | temINVALID_FLAG | verified |
| C11 | `src/xrpld/app/tx/detail/PayChan.cpp:436-441`; `flags_any_bit_allowed_without_fix1543` | tesSUCCESS, mask 0 | verified |
| C12 | `src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_inner_batch_without_batch_feature_invalid` | temINVALID_FLAG | verified |
| C13 | `src/xrpld/app/tx/detail/PayChan.cpp:446-448`; `preflight_balance_zero_bad_amount` | temBAD_AMOUNT | verified |
| C14 | `src/xrpld/app/tx/detail/PayChan.cpp:446-448`; `preflight_balance_nonxrp_bad_amount` | temBAD_AMOUNT | verified |
| C15 | `src/xrpld/app/tx/detail/PayChan.cpp:450-452`; `preflight_amount_zero_or_nonxrp_bad_amount` | temBAD_AMOUNT | verified |
| C16 | `src/xrpld/app/tx/detail/PayChan.cpp:454-455`; `preflight_balance_above_amount_bad_amount` | temBAD_AMOUNT | verified |
| C17 | `src/xrpld/app/tx/detail/PayChan.cpp:446-455`; `preflight_balance_equal_or_below_amount_passes` | tesSUCCESS | verified |
| C18 | `src/xrpld/app/tx/detail/PayChan.cpp:457-462`; `preflight_close_and_renew_malformed` | temMALFORMED | verified |
| C19 | `src/xrpld/app/tx/detail/PayChan.cpp:464-467`; `preflight_sig_without_pubkey_malformed` | temMALFORMED | verified |
| C20 | `src/xrpld/app/tx/detail/PayChan.cpp:464-467`; `preflight_sig_without_balance_malformed` | temMALFORMED | verified |
| C21 | `src/xrpld/app/tx/detail/PayChan.cpp:479-481`; `preflight_sig_bad_pubkey_type_malformed` | temMALFORMED | verified |
| C22 | `src/xrpld/app/tx/detail/PayChan.cpp:483-487; include/xrpl/protocol/PayChan.h:30-39`; `preflight_sig_invalid_bad_signature` | temBAD_SIGNATURE | verified |
| C23 | `src/xrpld/app/tx/detail/PayChan.cpp:473-474,483-487`; `preflight_sig_valid_passes_amount_defaults` | tesSUCCESS | verified |
| C24 | `src/xrpld/app/tx/detail/PayChan.cpp:490-492; src/libxrpl/ledger/CredentialHelpers.cpp:125-153`; `preflight_credentials_field_shape_malformed` | temMALFORMED; 8 distinct pass | verified |
| C25 | `src/xrpld/app/tx/detail/PayChan.cpp:500-501; src/xrpld/app/tx/detail/Transactor.h:232-238`; `preclaim_no_feature_base_success` | tesSUCCESS | verified |
| C26 | `src/xrpld/app/tx/detail/PayChan.cpp:503-508; src/libxrpl/ledger/CredentialHelpers.cpp:162-163`; `preclaim_feature_no_credentials_success` | tesSUCCESS | verified |
| C27 | `src/libxrpl/ledger/CredentialHelpers.cpp:168-173`; `preclaim_credential_missing_bad_credentials` | tecBAD_CREDENTIALS | verified |
| C28 | `src/libxrpl/ledger/CredentialHelpers.cpp:175-181`; `preclaim_credential_wrong_subject_bad_credentials` | tecBAD_CREDENTIALS | verified |
| C29 | `src/libxrpl/ledger/CredentialHelpers.cpp:183-187`; `preclaim_credential_not_accepted_bad_credentials` | tecBAD_CREDENTIALS | verified |
| C30 | `src/libxrpl/ledger/CredentialHelpers.cpp:155-193`; `preclaim_credential_valid_success` | tesSUCCESS; later bad ID fails | verified |
| C31 | `src/xrpld/app/tx/detail/PayChan.cpp:514-517`; `apply_no_channel_tec_no_target` | tecNO_TARGET, no effects | verified |
| C32 | `src/xrpld/app/tx/detail/PayChan.cpp:523-532,116-167`; `apply_cancelafter_reached_closes_before_permission` | tesSUCCESS, refund 800, erased | verified |
| C33 | `src/xrpld/app/tx/detail/PayChan.cpp:523-532`; `apply_expiration_reached_closes` | tesSUCCESS, owner count -1 | verified |
| C34 | `src/xrpld/app/tx/detail/PayChan.cpp:528-535`; `apply_before_expiry_no_close` | tesSUCCESS, no effects | verified |
| C35 | `src/xrpld/app/tx/detail/PayChan.cpp:534-535`; `apply_third_party_no_permission` | tecNO_PERMISSION | verified |
| C36 | `src/xrpld/app/tx/detail/PayChan.cpp:534-537,589-615`; `apply_no_balance_no_flags_src_success_noop` | tesSUCCESS, no effects | verified |
| C37 | `src/xrpld/app/tx/detail/PayChan.cpp:534-537,589-615`; `apply_no_balance_no_flags_dst_success_noop` | tesSUCCESS, no effects | verified |
| C38 | `src/xrpld/app/tx/detail/PayChan.cpp:537`; `apply_amount_without_balance_no_payment` | tesSUCCESS, no payment | verified |
| C39 | `src/xrpld/app/tx/detail/PayChan.cpp:543-544`; `apply_dst_claim_without_signature_bad_signature` | temBAD_SIGNATURE | verified |
| C40 | `src/xrpld/app/tx/detail/PayChan.cpp:543-544,579-586`; `apply_src_claim_without_signature_pays` | tesSUCCESS, dst +300 | verified |
| C41 | `src/xrpld/app/tx/detail/PayChan.cpp:546-551`; `apply_signature_pubkey_mismatch_bad_signer` | temBAD_SIGNER | verified |
| C42 | `src/xrpld/app/tx/detail/PayChan.cpp:553-554`; `apply_req_above_chan_funds_unfunded_payment` | tecUNFUNDED_PAYMENT | verified |
| C43 | `src/xrpld/app/tx/detail/PayChan.cpp:556-558`; `apply_req_equal_chan_balance_unfunded_payment` | tecUNFUNDED_PAYMENT | verified |
| C44 | `src/xrpld/app/tx/detail/PayChan.cpp:556-558`; `apply_req_below_chan_balance_unfunded_payment` | tecUNFUNDED_PAYMENT | verified |
| C45 | `src/xrpld/app/tx/detail/PayChan.cpp:560-562`; `apply_dst_account_absent_tec_no_dst` | tecNO_DST | verified |
| C46 | `src/xrpld/app/tx/detail/PayChan.cpp:566-569`; `apply_src_claim_disallow_xrp_tec_no_target` | tecNO_TARGET | verified |
| C47 | `src/xrpld/app/tx/detail/PayChan.cpp:566-569,579-586`; `apply_dst_claim_disallow_xrp_still_pays` | tesSUCCESS | verified |
| C48 | `src/xrpld/app/tx/detail/PayChan.cpp:571-577; src/libxrpl/ledger/CredentialHelpers.cpp:360-394`; `apply_deposit_auth_failure_passthrough` | helper result propagates | verified |
| C49 | `src/xrpld/app/tx/detail/PayChan.cpp:579-586`; `apply_successful_claim_delta_only` | dst +300, Amount unchanged | verified |
| C50 | `src/xrpld/app/tx/detail/PayChan.cpp:589-595`; `renew_by_src_clears_expiration` | tesSUCCESS, expiration cleared | verified |
| C51 | `src/xrpld/app/tx/detail/PayChan.cpp:589-593`; `renew_by_dst_no_permission` | tecNO_PERMISSION | verified |
| C52 | `src/xrpld/app/tx/detail/PayChan.cpp:597-602,116-167`; `close_by_dst_immediate_refund_erase` | refund 800, erase last | verified |
| C53 | `src/xrpld/app/tx/detail/PayChan.cpp:600-602,160-167`; `close_by_src_dry_immediate_zero_refund` | erased, refund 0 | verified |
| C54 | `src/xrpld/app/tx/detail/PayChan.cpp:604-612`; `close_by_src_not_dry_sets_settle_expiration` | expiration 1100, stays open | verified |
| C55 | `src/xrpld/app/tx/detail/PayChan.cpp:604-612`; `close_by_src_expiration_only_moves_earlier` | earlier kept, later lowered | verified |
| C56 | `src/xrpld/app/tx/detail/PayChan.cpp:537-586,597-602`; `claim_then_close_dst_pays_then_refunds_rest` | dst +300, refund 500 | verified |
| C57 | `src/xrpld/app/tx/detail/PayChan.cpp:579-593`; `claim_then_renew_dst_tec_after_payment_block` | tecNO_PERMISSION after payment block | verified |
| C58 | `src/xrpld/app/tx/detail/PayChan.cpp:116-167`; `close_helper_failures_and_recipient_dir_gate` | tefBAD_LEDGER / tefINTERNAL, no erase | verified |
| C59 | `src/xrpld/app/tx/detail/Transactor.h:416-434; src/xrpld/app/tx/detail/applySteps.cpp:196-221`; `flow_precedence_chain` | earliest stage wins | verified |
| C60 | `src/xrpld/app/tx/detail/PayChan.cpp:429-615`; `flow_full_success_claim_and_close` | tesSUCCESS, dst +300, erase last | verified |
