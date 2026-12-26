# PayChanClaim — source evidence report

Pinned upstream: `postfiatorg/postfiatd` at commit `0085a1ff885d6a446369cf73a4430f75af22be55`. Every line citation below was taken
from a local checkout of that commit with `grep -n` / direct reading; no other source was used for line numbers.

Labels: [FAKTA] is a fact read directly from the pinned source, with its citation (source-proven). [ANALISIS] is modelled inference
about how those facts compose. [ESTIMASI] is a numeric example computed from a stated rule, not a measured value. The accompanying
harness (`harness/model.py`) is synthetic: it does not execute postfiatd, builds and links no upstream code, and observes no ledger.
It mirrors branch order only. Section A8 separates what is source-proven, what is only modelled, and what is unproven / not
executed.

## A1. Format, feature gates, and flags

- [FAKTA] The transaction type is `ttPAYCHAN_CLAIM`, numeric type 15, handled by class `PaymentChannelClaim`
  (`include/xrpl/protocol/detail/transactions.macro:231`), which is an alias for `PayChanClaim`
  (`src/xrpld/app/tx/detail/PayChan.h:107`). The macro comment states the type submits a claim against an existing unidirectional
  payment channel (`include/xrpl/protocol/detail/transactions.macro:230`).
- [FAKTA] The macro entry marks the type `Delegation::delegatable` (`include/xrpl/protocol/detail/transactions.macro:232`), gives it
  amendment `uint256{}` (`include/xrpl/protocol/detail/transactions.macro:233`), and assigns `noPriv`
  (`include/xrpl/protocol/detail/transactions.macro:234`).
- [FAKTA] The type-specific format lists one required field, `sfChannel`, and five optional fields: `sfAmount`, `sfBalance`,
  `sfSignature`, `sfPublicKey`, and `sfCredentialIDs` (`include/xrpl/protocol/detail/transactions.macro:235-242`).
- [FAKTA] Type-specific field codes: `sfChannel` UINT256 code 22 (`include/xrpl/protocol/detail/sfields.macro:208`), `sfAmount`
  AMOUNT code 1 (`include/xrpl/protocol/detail/sfields.macro:252`), `sfBalance` AMOUNT code 2
  (`include/xrpl/protocol/detail/sfields.macro:253`), `sfPublicKey` VL code 1 (`include/xrpl/protocol/detail/sfields.macro:289`),
  `sfSignature` VL code 6 (`include/xrpl/protocol/detail/sfields.macro:294`), and `sfCredentialIDs` VECTOR256 code 5
  (`include/xrpl/protocol/detail/sfields.macro:356`).
- [FAKTA] The common fields shared by all transaction formats are added to the type-specific fields
  (`src/libxrpl/protocol/TxFormats.cpp:58-60`): required `sfTransactionType`, `sfAccount`, `sfSequence`, `sfFee`, and
  `sfSigningPubKey`, and optional `sfFlags`, `sfSourceTag`, `sfPreviousTxnID`, `sfLastLedgerSequence`, `sfAccountTxnID`,
  `sfOperationLimit`, `sfMemos`, `sfTicketSequence`, `sfTxnSignature`, `sfSigners`, `sfNetworkID`, and `sfDelegate`
  (`src/libxrpl/protocol/TxFormats.cpp:32-50`).
- [FAKTA] Common field codes include `sfTransactionType` UINT16 code 2 (`include/xrpl/protocol/detail/sfields.macro:51`),
  `sfNetworkID` UINT32 code 1 (`include/xrpl/protocol/detail/sfields.macro:67`), `sfFlags` UINT32 code 2 and `sfSequence` UINT32
  code 4 (`include/xrpl/protocol/detail/sfields.macro:68`, `include/xrpl/protocol/detail/sfields.macro:70`),
  `sfLastLedgerSequence` UINT32 code 27 (`include/xrpl/protocol/detail/sfields.macro:95`), `sfOperationLimit` UINT32 code 29
  (`include/xrpl/protocol/detail/sfields.macro:97`), `sfTicketSequence` UINT32 code 41
  (`include/xrpl/protocol/detail/sfields.macro:109`), `sfAccountTxnID` UINT256 code 9
  (`include/xrpl/protocol/detail/sfields.macro:193`), `sfFee` AMOUNT code 8 (`include/xrpl/protocol/detail/sfields.macro:259`),
  `sfSigningPubKey` VL code 3 (`include/xrpl/protocol/detail/sfields.macro:291`), `sfAccount` ACCOUNT code 1
  (`include/xrpl/protocol/detail/sfields.macro:324`), `sfDelegate` ACCOUNT code 12
  (`include/xrpl/protocol/detail/sfields.macro:335`), `sfSigners` ARRAY code 3 (`include/xrpl/protocol/detail/sfields.macro:420`),
  and `sfMemos` ARRAY code 9 (`include/xrpl/protocol/detail/sfields.macro:426`).
- [ANALISIS] There is no destination, expiration, or settle-delay field in this transaction's format: the caller names a channel by
  its 256-bit ID and optionally a requested cumulative balance, and everything else (owner, destination, funds, paid balance,
  signing key, timing) is read from the stored entry. The `sfAmount` field is not a payment amount; it only bounds the authorized
  claim in preflight (A2) and is never read in `doApply` (A4).
- [FAKTA] Transaction construction applies the type template and may throw (`src/libxrpl/protocol/STTx.cpp:90-94`); a missing
  required field, including `sfChannel`, is therefore rejected before any result code exists.
- [ANALISIS] The harness labels that outcome `format_rejected`; it is a modelling label, not a TER from the source.
- [FAKTA] There is no feature gate for this type itself. The amendment slot is `uint256{}`
  (`include/xrpl/protocol/detail/transactions.macro:233`); the feature map is built from that slot
  (`src/libxrpl/protocol/Permissions.cpp:33-36`), and `getTxFeature` returns no feature when the stored value is `uint256{}`
  (`src/libxrpl/protocol/Permissions.cpp:158-160`). Generic preflight returns `temDISABLED` from the type gate only when a feature
  exists and is not enabled (`src/xrpld/app/tx/detail/Transactor.h:416-420`), so that return cannot fire for this type.
- [FAKTA] The transactor does define `checkExtraFeatures` (`src/xrpld/app/tx/detail/PayChan.h:91-92`): it returns true when
  `sfCredentialIDs` is absent or `featureCredentials` is enabled (`src/xrpld/app/tx/detail/PayChan.cpp:429-434`), and generic
  preflight maps a false return to `temDISABLED` (`src/xrpld/app/tx/detail/Transactor.h:422-423`). Carrying credential IDs is
  therefore the one amendment-gated shape of this otherwise ungated type.
- [FAKTA] `featureCredentials` is the `Credentials` feature, `featureDepositAuth` is the `DepositAuth` feature, and `fix1543` and
  `fixPayChanRecipientOwnerDir` are fix amendments, all declared supported with default-yes voting
  (`include/xrpl/protocol/detail/features.macro:61`, `include/xrpl/protocol/detail/features.macro:111`,
  `include/xrpl/protocol/detail/features.macro:121`, `include/xrpl/protocol/detail/features.macro:124`).
- [ANALISIS] Delegation is permitted for this type (`include/xrpl/protocol/detail/transactions.macro:232`), and the generic
  delegation check allows delegation for a type with no required amendment regardless of the delegate fix state
  (`src/libxrpl/protocol/Permissions.cpp:182-188`). The harness does not model delegation execution (A8).
- [FAKTA] The class uses the `Normal` consequences factory (`src/xrpld/app/tx/detail/PayChan.h:85`) and derives directly from
  `Transactor` (`src/xrpld/app/tx/detail/PayChan.h:82`). Its declared surface is exactly `checkExtraFeatures`, `getFlagsMask`,
  `preflight`, `preclaim`, and `doApply` (`src/xrpld/app/tx/detail/PayChan.h:91-104`); there is no `makeTxConsequences` override,
  unlike the create and fund transactors in the same header.
- [FAKTA] `noPriv` is privilege value `0x0000`, meaning the transaction can perform none of the enumerated privileged operations
  (`src/xrpld/app/tx/detail/InvariantCheck.cpp:68-70`).
- [FAKTA] Generic preflight order is type feature, extra features, `preflight1` (which receives the transactor's flag mask), the
  transactor's own `preflight`, `preflight2`, then `preflightSigValidated`
  (`src/xrpld/app/tx/detail/Transactor.h:416-434`).
- [FAKTA] The transactor defines `getFlagsMask` (`src/xrpld/app/tx/detail/PayChan.h:94-95`): it returns `tfPayChanClaimMask` when
  `fix1543` is enabled and 0 otherwise, with the comment that 0 means allow any flags
  (`src/xrpld/app/tx/detail/PayChan.cpp:436-441`).
- [FAKTA] The claim flag bits are named `tfRenew` (`0x00010000`) and `tfClose` (`0x00020000`); there is no `tfPayChanRenew` or
  `tfPayChanClose` name at this pin, and `tfPayChanClaimMask` is `~(tfUniversal | tfRenew | tfClose)`
  (`include/xrpl/protocol/TxFlags.h:134-136`), where `tfUniversal` is `tfFullyCanonicalSig | tfInnerBatchTxn`
  (`include/xrpl/protocol/TxFlags.h:60-63`).
- [ESTIMASI] With `fix1543` on, the permitted bits evaluate to `0xC0030000` and the mask to `0x3FFCFFFF`; flags `0x00010000`,
  `0x00020000`, `0x80000000`, and `0x40000000` pass the mask check, while `0x00000001`, `0x00040000`, and `0xFFFFFFFF` intersect
  it. With `fix1543` off the mask is 0 and every bit pattern passes the mask check.
- [FAKTA] Generic `preflight0` returns `temINVALID_FLAG` when `ctx.tx.getFlags() & flagMask` is nonzero
  (`src/xrpld/app/tx/detail/Transactor.cpp:87-93`), and it is called from `preflight1`
  (`src/xrpld/app/tx/detail/Transactor.cpp:183-184`). Separately, `preflight1` returns `temMALFORMED` when `sfTicketSequence` is
  present but `featureTicketBatch` is not enabled (`src/xrpld/app/tx/detail/Transactor.cpp:168-172`), `temDISABLED` or
  `temBAD_SIGNER` around a delegate field (`src/xrpld/app/tx/detail/Transactor.cpp:174-181`), and `temINVALID_FLAG` when
  `tfInnerBatchTxn` is set but `featureBatch` is not enabled (`src/xrpld/app/tx/detail/Transactor.cpp:234-235`).
- [ANALISIS] The inner-batch check is independent of `fix1543`: even when the mask allows any bits, an inner-batch claim without
  `featureBatch` is still `temINVALID_FLAG`. The harness models the mask and inner-batch checks; it does not model the ticket or
  delegate field checks (A8).
- [FAKTA] The ledger entry is `ltPAYCHAN`, code `0x0078` (`include/xrpl/protocol/detail/ledger_entries.macro:369`), with required
  `sfAccount`, `sfDestination`, `sfAmount`, `sfBalance`, `sfPublicKey`, `sfSettleDelay`, `sfOwnerNode`, `sfPreviousTxnID`, and
  `sfPreviousTxnLgrSeq`, and optional `sfSequence`, `sfExpiration`, `sfCancelAfter`, `sfSourceTag`, `sfDestinationTag`, and
  `sfDestinationNode` (`include/xrpl/protocol/detail/ledger_entries.macro:370-385`).
- [FAKTA] Entry field codes beyond the transaction fields include `sfExpiration` UINT32 code 10
  (`include/xrpl/protocol/detail/sfields.macro:76`), `sfOwnerCount` UINT32 code 13 on the account entry
  (`include/xrpl/protocol/detail/sfields.macro:79`), `sfCancelAfter` UINT32 code 36
  (`include/xrpl/protocol/detail/sfields.macro:104`), `sfSettleDelay` UINT32 code 39
  (`include/xrpl/protocol/detail/sfields.macro:107`), `sfOwnerNode` UINT64 code 4
  (`include/xrpl/protocol/detail/sfields.macro:142`), `sfDestinationNode` UINT64 code 9
  (`include/xrpl/protocol/detail/sfields.macro:147`), and `sfDestination` ACCOUNT code 3
  (`include/xrpl/protocol/detail/sfields.macro:326`).
- [FAKTA] At creation the entry key is `keylet::payChan(src, dst, seq)`, hashing source, destination, and sequence under the
  XRP_PAYMENT_CHANNEL namespace into an `ltPAYCHAN` key (`src/libxrpl/protocol/Indexes.cpp:403-408`); the claim instead constructs
  `Keylet(ltPAYCHAN, ctx.tx[sfChannel])` directly from the supplied ID (`src/xrpld/app/tx/detail/PayChan.cpp:514`), and the same
  construction keys the preflight signature message (`src/xrpld/app/tx/detail/PayChan.cpp:479`).
- [ANALISIS] `sfChannel` is therefore a raw entry key, not a recomputed hash: any 256-bit value is well-formed at the format layer,
  and a value naming no entry is an apply-stage outcome (`tecNO_TARGET`, A4), not a format or preflight outcome.

## A2. Preflight (own)

- [FAKTA] Step 1: if `sfBalance` is present and is not XRP or is zero or negative, the result is `temBAD_AMOUNT`
  (`src/xrpld/app/tx/detail/PayChan.cpp:446-448`). Step 2: the same test on `sfAmount` gives the same code
  (`src/xrpld/app/tx/detail/PayChan.cpp:450-452`). Step 3: if both are present and balance exceeds amount, `temBAD_AMOUNT`
  (`src/xrpld/app/tx/detail/PayChan.cpp:454-455`).
- [ANALISIS] The amount semantics are cumulative, not incremental: `sfBalance` is the total paid after this claim and `sfAmount` is
  the total the signature authorizes, so the check is requested-total not above authorized-total. Either field alone, or neither,
  passes these steps; a close-only or renew-only claim needs neither.
- [FAKTA] Step 4: if both `tfClose` and `tfRenew` are set, the result is `temMALFORMED`
  (`src/xrpld/app/tx/detail/PayChan.cpp:457-462`). This check runs regardless of `fix1543`, because it is in own preflight, not in
  the flag mask (A1).
- [FAKTA] Step 5, only if `sfSignature` is present: a missing `sfPublicKey` or a missing `sfBalance` gives `temMALFORMED`
  (`src/xrpld/app/tx/detail/PayChan.cpp:464-467`). The authorized amount is `sfAmount` when present and the requested balance
  otherwise (`src/xrpld/app/tx/detail/PayChan.cpp:473-474`); a further requested-above-authorized test returns `temBAD_AMOUNT`
  (`src/xrpld/app/tx/detail/PayChan.cpp:476-477`).
- [ANALISIS] That second amount test is unreachable as written: step 3 already rejected balance above amount, and when amount is
  absent the authorized amount equals the requested balance. It is mirrored in the harness for branch fidelity, not because any
  input reaches it.
- [FAKTA] Still in step 5: an unrecognised public key type gives `temMALFORMED`
  (`src/xrpld/app/tx/detail/PayChan.cpp:479-481`), then the signature is verified canonically over the serialized authorization
  (`src/xrpld/app/tx/detail/PayChan.cpp:483-487`), which is the `paymentChannelClaim` hash prefix, the channel key, and the
  authorized amount in drops as a 64-bit integer (`include/xrpl/protocol/PayChan.h:30-39`,
  `include/xrpl/protocol/HashPrefix.h:87`); verification failure is `temBAD_SIGNATURE`
  (`src/xrpld/app/tx/detail/PayChan.cpp:486-487`).
- [ANALISIS] Preflight verifies the signature against the caller-supplied `sfPublicKey`, not against the channel's stored key: a
  signature by any key over this channel and amount passes preflight, and only `doApply` compares the supplied key with the stored
  one (`temBAD_SIGNER`, A4). The comment in the source states the signature is checked whenever present, even when the owner
  submits the claim and none was needed (`src/xrpld/app/tx/detail/PayChan.cpp:469-471`).
- [FAKTA] Step 6: `credentials::checkFields` runs last; its failure propagates
  (`src/xrpld/app/tx/detail/PayChan.cpp:490-492`), and otherwise preflight returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/PayChan.cpp:494`). `checkFields` passes when `sfCredentialIDs` is absent, and returns `temMALFORMED`
  for an empty array, more than `maxCredentialsArraySize` entries, or duplicate IDs
  (`src/libxrpl/ledger/CredentialHelpers.cpp:125-153`), where the maximum is 8 (`include/xrpl/protocol/Protocol.h:247`).
- [ANALISIS] `checkFields` runs even when `featureCredentials` is off, but that state is unreachable with credential IDs present
  because `checkExtraFeatures` already returned `temDISABLED` earlier in generic preflight (A1); without credential IDs it is a
  no-op. Own preflight reads no ledger state: the channel entry, its balance, and its stored key are all apply-stage reads.
- [FAKTA] The upstream test suite exercises these branches: non-XRP and negative balance/amount combinations give
  `temBAD_AMOUNT` (`src/test/app/PayChan_test.cpp:142-151`), claiming more than the authorized amount gives `temBAD_AMOUNT`
  (`src/test/app/PayChan_test.cpp:154-159`), and the owner claiming without a signature succeeds
  (`src/test/app/PayChan_test.cpp:162-168`).

## A3. Preclaim: credentials only

- [FAKTA] Before the transactor's preclaim runs, generic dispatch performs sequence-proxy, prior-transaction/last-ledger, and
  signature checks, then fee and permission checks, returning early on any failure
  (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).
- [ANALISIS] A generic failure therefore precedes and masks every claim-specific outcome below; the harness models that ordering
  with a passthrough but does not reimplement those generic checks.
- [FAKTA] If `featureCredentials` is not enabled, preclaim returns the base `Transactor::preclaim`
  (`src/xrpld/app/tx/detail/PayChan.cpp:500-501`), which does nothing after the generic checks and returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/Transactor.h:232-238`).
- [FAKTA] If `featureCredentials` is enabled, preclaim runs only `credentials::valid` against the transaction account and
  propagates its failure (`src/xrpld/app/tx/detail/PayChan.cpp:503-506`), otherwise returning `tesSUCCESS`
  (`src/xrpld/app/tx/detail/PayChan.cpp:508`); the base preclaim is not called on this branch, which changes nothing because the
  base body is empty.
- [FAKTA] `credentials::valid` passes when `sfCredentialIDs` is absent; otherwise each named credential must exist, must have the
  transaction account as subject, and must carry `lsfAccepted`, with any failure giving `tecBAD_CREDENTIALS`
  (`src/libxrpl/ledger/CredentialHelpers.cpp:155-193`). `lsfAccepted` is `0x00010000`
  (`include/xrpl/protocol/LedgerFormats.h:204`). A comment in the helper states expiration checks happen in `doApply`, not here
  (`src/libxrpl/ledger/CredentialHelpers.cpp:189`).
- [ANALISIS] Preclaim never reads the channel, the account balance, or any reserve: existence of the channel, caller permission,
  fundedness, and destination state are all `doApply` outcomes (A4). There is no account-existence or reserve branch in this
  transactor's preclaim at all, in either feature state.

## A4. Apply: absent channel, expiry close, permission, payment

- [FAKTA] `doApply` peeks `Keylet(ltPAYCHAN, sfChannel)`; if no entry exists the result is `tecNO_TARGET`
  (`src/xrpld/app/tx/detail/PayChan.cpp:514-517`), not `tecNO_ENTRY`. It then reads source, destination, and transaction account
  from the entry and transaction (`src/xrpld/app/tx/detail/PayChan.cpp:519-521`).
- [FAKTA] Expiry is checked before permission: if `sfCancelAfter` is present and the parent close time is at or after it, or
  `sfExpiration` is present and the close time is at or after it, `doApply` returns `closeChannel` on the entry immediately
  (`src/xrpld/app/tx/detail/PayChan.cpp:523-532`). The comparison is `>=`, so the exact expiry second already closes.
- [ANALISIS] Any account can therefore trigger the closing of an expired channel with this transaction, including a third party
  with no claim and no flags, and any balance or flag content of that transaction is ignored because the return happens first.
  The upstream suite exercises a third party closing after expiry succeeding where the same call before expiry gives
  `tecNO_PERMISSION` (`src/test/app/PayChan_test.cpp:398-403`).
- [FAKTA] Permission: a caller who is neither source nor destination gets `tecNO_PERMISSION`
  (`src/xrpld/app/tx/detail/PayChan.cpp:534-535`).
- [ANALISIS] With no `sfBalance` and no flags, both source and destination callers then succeed as a no-op: the payment block is
  gated on `sfBalance` presence (`src/xrpld/app/tx/detail/PayChan.cpp:537`), and `sfAmount` alone never opens it, so an
  amount-only claim moves nothing.
- [FAKTA] Inside the payment block, in order: a destination caller without `sfSignature` gets `temBAD_SIGNATURE`
  (`src/xrpld/app/tx/detail/PayChan.cpp:543-544`); a present signature whose `sfPublicKey` differs from the channel's stored
  `sfPublicKey` gets `temBAD_SIGNER` (`src/xrpld/app/tx/detail/PayChan.cpp:546-551`); a requested balance above the channel
  `sfAmount` gets `tecUNFUNDED_PAYMENT` (`src/xrpld/app/tx/detail/PayChan.cpp:553-554`); a requested balance at or below the
  channel `sfBalance` also gets `tecUNFUNDED_PAYMENT` (`src/xrpld/app/tx/detail/PayChan.cpp:556-558`); an absent destination
  account entry gets `tecNO_DST` (`src/xrpld/app/tx/detail/PayChan.cpp:560-562`).
- [ANALISIS] The two `tecUNFUNDED_PAYMENT` branches make the paid total strictly monotone and capped by the sequestered funds:
  re-claiming the same total, or a lower one, is a failure rather than a no-op, unlike cancelling an absent offer. The signature
  requirement is asymmetric: the destination must present the owner's authorization, the source needs none, but a signature
  presented by either is key-checked here and cryptographically checked in preflight (A2).
- [FAKTA] Deposit authorization, still inside the payment block: with `featureDepositAuth` off, a source-initiated claim to a
  destination carrying `lsfDisallowXRP` gets `tecNO_TARGET` (`src/xrpld/app/tx/detail/PayChan.cpp:564-569`), where
  `lsfDisallowXRP` is `0x00080000` (`include/xrpl/protocol/LedgerFormats.h:130`). With the feature on, `verifyDepositPreauth`
  runs with the transaction account as sender and its failure propagates
  (`src/xrpld/app/tx/detail/PayChan.cpp:571-577`).
- [FAKTA] `verifyDepositPreauth` returns `tecEXPIRED` first if credential IDs are present and any named credential is expired and
  removed; then, only if the destination carries `lsfDepositAuth` (`0x01000000`,
  `include/xrpl/protocol/LedgerFormats.h:136`) and sender differs from destination, it requires a deposit-preauth entry or
  credential authorization, failing with `tecNO_PERMISSION` or the credential helper's result; otherwise it succeeds
  (`src/libxrpl/ledger/CredentialHelpers.cpp:360-394`).
- [ANALISIS] Two consequences: a destination-initiated claim is never blocked by its own `lsfDisallowXRP` flag when
  `featureDepositAuth` is off, because that check requires a source caller; and with the feature on, a destination caller passes
  the deposit-auth test trivially (sender equals destination) while a source caller needs preauthorization from the destination.
  The expired-credential `tecEXPIRED` can fire even when the destination does not require deposit authorization, because it is
  checked before the flag.
- [FAKTA] Payment itself: the channel `sfBalance` is set to the requested balance, the destination account balance increases by
  exactly the requested-minus-previous delta, and both entries are updated
  (`src/xrpld/app/tx/detail/PayChan.cpp:579-586`).
- [ESTIMASI] Channel `sfAmount` 1000 drops and `sfBalance` 200, requested 500: the destination gains 300, the channel balance
  becomes 500, the channel amount stays 1000, and a later close refunds 500 to the source. Requested 1000 (dry) pays a delta of
  800 and leaves a zero refund.
- [ANALISIS] Balance, owner, and reserve effects of a plain claim are exactly that delta credit: the source account is not debited
  (funds were sequestered at creation), the channel `sfAmount` is unchanged, no owner count changes, no reserve is checked or
  released, and the channel stays open. No branch in this transactor checks the destination reserve or creates the destination
  account; an absent destination is `tecNO_DST`, full stop.

## A5. Apply: renew, close, and the closeChannel helper

- [FAKTA] After the payment block, `tfRenew` requires the source caller, failing with `tecNO_PERMISSION` for the destination, and
  clears `sfExpiration` (`src/xrpld/app/tx/detail/PayChan.cpp:589-595`). The upstream suite exercises destination renew failing
  and source renew succeeding (`src/test/app/PayChan_test.cpp:502-506`).
- [ANALISIS] Renew runs after payment, so a destination claim carrying `tfRenew` executes the payment block first and only then
  returns `tecNO_PERMISSION` in-function. Whether that payment persists is surrounding apply machinery, not this transactor: a tec
  result without the retry flag is a hard fail that resets the context, re-charging only fee and sequence
  (`src/xrpld/app/tx/detail/Transactor.cpp:1278-1282`, `src/xrpld/app/tx/detail/Transactor.cpp:1346-1372`,
  `src/xrpld/app/tx/applySteps.h:47-51`). The harness records the in-function effect order and does not claim persistence (A8).
- [FAKTA] `tfClose` closes immediately, via `closeChannel`, when the caller is the destination or the channel is dry
  (`sfBalance` equal to `sfAmount`, read after any payment in the same transaction)
  (`src/xrpld/app/tx/detail/PayChan.cpp:597-602`). Otherwise the source close sets `sfExpiration` to parent close time plus
  `sfSettleDelay`, but only when there is no current expiration or the current one is later than that settle time
  (`src/xrpld/app/tx/detail/PayChan.cpp:604-612`), and the transaction then returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/PayChan.cpp:615`).
- [ANALISIS] A source close therefore never extends an existing earlier expiration and never closes a non-dry channel at once: it
  arms the expiry that a later touching transaction (any caller, A4) or the destination's own close will execute. The settle
  comparison uses the expiration captured before the payment and renew blocks
  (`src/xrpld/app/tx/detail/PayChan.cpp:523`), which is unobservable in the renew case because close and renew together are
  rejected in preflight (A2).
- [ESTIMASI] Close time 1000 and settle delay 100: a source close with no expiration sets expiration 1100; with expiration 1050 it
  keeps 1050; with expiration 2000 it lowers it to 1100.
- [FAKTA] `closeChannel` is a file-local helper (`src/xrpld/app/tx/detail/PayChan.cpp:116-121`). Step 1: remove the entry from the
  source owner directory at `sfOwnerNode`; failure is `tefBAD_LEDGER`, marked `LCOV_EXCL_START/STOP`
  (`src/xrpld/app/tx/detail/PayChan.cpp:123-135`). Step 2: only if `sfDestinationNode` is present and
  `fixPayChanRecipientOwnerDir` is enabled, remove it from the recipient owner directory; failure is `tefBAD_LEDGER`, also
  coverage-excluded (`src/xrpld/app/tx/detail/PayChan.cpp:137-150`).
- [FAKTA] Step 3: peek the source account; absent gives `tefINTERNAL`, marked `LCOV_EXCL_LINE`
  (`src/xrpld/app/tx/detail/PayChan.cpp:152-155`). Step 4: credit the source account balance with `sfAmount` minus `sfBalance`,
  decrement its owner count by one, and update it (`src/xrpld/app/tx/detail/PayChan.cpp:157-163`), under an assertion that amount
  is at least balance (`src/xrpld/app/tx/detail/PayChan.cpp:157-159`). Step 5: erase the channel entry and return `tesSUCCESS`
  (`src/xrpld/app/tx/detail/PayChan.cpp:165-167`).
- [FAKTA] The owner-count helper returns silently on a null account entry; otherwise it confines the adjusted count, records the
  change, writes `sfOwnerCount`, and updates the entry (`src/libxrpl/ledger/View.cpp:1110-1126`). In `closeChannel` the account
  entry is already required non-null by step 3, so the null path is not reachable from this helper.
- [ANALISIS] Close is the only path that releases reserve-relevant state: owner count drops by exactly one and the unclaimed
  remainder returns to the source, while amounts already claimed stay with the destination. The recipient-directory step is
  doubly gated (node present and fix enabled), so a pre-fix channel, or a claim executed with the fix disabled, leaves any
  recipient directory reference untouched by this helper. No failure path erases the entry or credits the refund, because both
  happen after every directory removal; partial-effect persistence after a tef return is apply machinery, not modelled (A8).

## A6. Ordering composition

- [ANALISIS] The complete modelled order is: format construction; the absent type gate; `checkExtraFeatures`; generic flag checks
  (mask, then inner-batch); own preflight (balance, amount, balance-above-amount, close-plus-renew, signature block, credential
  field shape); generic preclaim passthrough; credential preclaim; then `doApply` (absent channel, expiry close, permission,
  payment block, renew, close), with `closeChannel` (owner directory, gated recipient directory, source peek, refund and owner
  count, erase) as the terminal helper on three distinct entries: expiry, destination close, and dry source close. Each stage's
  failure masks every later stage.
- [ANALISIS] Three distinct conditions share `temMALFORMED`: close-plus-renew, signature without key or balance (or with a bad key
  type), and malformed credential IDs. Three share `temBAD_AMOUNT` in preflight alone. `tecNO_PERMISSION` arises at three depths:
  third-party caller, destination renew, and deposit-preauth failure. `tecNO_TARGET` means both no such channel and, with
  `featureDepositAuth` off, a source claim into a disallow-XRP destination. The code alone does not identify the branch; the
  inputs and feature state do.
- [ANALISIS] Feature state changes outcomes without any input change: credential IDs flip from `temDISABLED` to admissible with
  `featureCredentials`; arbitrary flag bits flip from allowed to `temINVALID_FLAG` with `fix1543`; the disallow-XRP outcome
  flips from `tecNO_TARGET` to a deposit-preauth test with `featureDepositAuth`; recipient-directory cleanup appears with
  `fixPayChanRecipientOwnerDir`. Any evidence statement about this type that omits feature state is incomplete.
- [FAKTA] `tesSUCCESS` is code 0 (`include/xrpl/protocol/TER.h:244`). `temMALFORMED` is -299
  (`include/xrpl/protocol/TER.h:87`), with `temBAD_AMOUNT` next (`include/xrpl/protocol/TER.h:89`), `temBAD_SIGNATURE`
  (`include/xrpl/protocol/TER.h:105`), `temINVALID_FLAG` (`include/xrpl/protocol/TER.h:111`), `temDISABLED`
  (`include/xrpl/protocol/TER.h:114`), and `temBAD_SIGNER` (`include/xrpl/protocol/TER.h:115`) following in declaration order.
- [ESTIMASI] Counting from `temMALFORMED` at -299 in declaration order gives `temBAD_AMOUNT` -298, `temBAD_SIGNATURE` -281,
  `temINVALID_FLAG` -275, `temDISABLED` -272, and `temBAD_SIGNER` -271; these are arithmetic on the cited declarations, not
  separately read constants.
- [FAKTA] `tefFAILURE` is -199 (`include/xrpl/protocol/TER.h:166`), with `tefBAD_LEDGER`
  (`include/xrpl/protocol/TER.h:170`) and `tefINTERNAL` (`include/xrpl/protocol/TER.h:173`) following in declaration order. The
  tec codes here are explicit constants: `tecUNFUNDED_PAYMENT` 104 (`include/xrpl/protocol/TER.h:285`), `tecNO_DST` 124
  (`include/xrpl/protocol/TER.h:290`), `tecNO_TARGET` 138 (`include/xrpl/protocol/TER.h:304`), `tecNO_PERMISSION` 139
  (`include/xrpl/protocol/TER.h:305`), `tecEXPIRED` 148 (`include/xrpl/protocol/TER.h:314`), and `tecBAD_CREDENTIALS` 193
  (`include/xrpl/protocol/TER.h:359`).
- [ESTIMASI] The same tem/tef counting gives `tefBAD_LEDGER` -195 and `tefINTERNAL` -192.
- [ANALISIS] Complete negative-case map, in the order the checks can first fire: missing required field (construction rejection, no
  TER); credential IDs without `featureCredentials` (`temDISABLED`); a flag bit outside the claim mask with `fix1543` on, or the
  inner-batch bit without `featureBatch` (`temINVALID_FLAG`); non-XRP, zero, or negative balance or amount, or balance above
  amount (`temBAD_AMOUNT`); close-plus-renew, signature without key/balance, bad key type, or malformed credential IDs
  (`temMALFORMED`); bad claim signature (`temBAD_SIGNATURE` in preflight); generic preclaim failure (passthrough); missing,
  foreign, or unaccepted credential (`tecBAD_CREDENTIALS`); absent channel (`tecNO_TARGET`); third-party caller on a live channel
  (`tecNO_PERMISSION`); destination claim without signature (`temBAD_SIGNATURE` in apply); supplied key not the channel key
  (`temBAD_SIGNER`); requested total above funds or not above already-paid (`tecUNFUNDED_PAYMENT`); absent destination
  (`tecNO_DST`); disallow-XRP destination on a source claim without `featureDepositAuth` (`tecNO_TARGET`); expired credential or
  missing deposit preauthorization with the feature on (`tecEXPIRED` / `tecNO_PERMISSION`); destination renew
  (`tecNO_PERMISSION`); owner- or recipient-directory removal failure (`tefBAD_LEDGER`); source account absent at close
  (`tefINTERNAL`). No reserve, insufficient-fee, wrong-destination-field, or channel-already-closed case exists in this path;
  an already-closed channel is simply the absent-channel case.
- [ANALISIS] The code families split by where the truth lives: caller-shape problems are tem codes decided without the ledger,
  ledger-state disagreements are tec codes decided in preclaim or apply, and every tef code indicates ledger inconsistency rather
  than a malformed request, matching the coverage-exclusion marks on those returns (A5).

## A8. Limitations: proven, modelled, unproven

- Source-proven [FAKTA]: format and field codes, the absent type gate, the credential extra-feature gate, the fix1543 flag mask
  and the actual `tfRenew`/`tfClose` bit names and values, preflight branch order including the unreachable second amount test,
  credential-only preclaim, expiry-close-before-permission, the payment block order and delta arithmetic, renew and close
  semantics, the `closeChannel` step order and its recipient-directory gating, and the result codes, as cited above, at the
  single pinned commit named at the top. Behaviour at any other commit is out of scope.
- Modelled only [ANALISIS]/[ESTIMASI]: the harness mirrors that branch order in Python with synthetic inputs, amounts as
  (is-XRP, drops) pairs, and deposit-preauth and generic-preclaim outcomes as passthrough inputs. It does not execute postfiatd,
  does not serialize transactions, does not verify real signatures or public key types, and observes no ledger, so it cannot
  evidence consensus, fee, sequence-proxy, ticket, delegation, multisign, or reserve behaviour beyond the rules stated in the
  source. Numeric TER values counted from declaration order, flag-mask arithmetic, and all drop examples are modelled
  interpretations of the cited code, checked for internal consistency by the harness cases, not measured on a ledger.
- Unproven / not executed: paths the source marks coverage-excluded (both `tefBAD_LEDGER` returns and the `tefINTERNAL` return in
  `closeChannel`) are modelled from the code text; no claim is made that upstream tests reach them. Partial-effect persistence
  after a tec or tef return (notably payment-then-destination-renew and directory-removal-then-failure), invariant enforcement,
  metadata contents, owner-count confinement at its limits, credential expiry removal internals, and directory-page behaviour are
  not analysed beyond the cited reset rule. The missing-required-field path produces no TER in the source; its harness label is a
  modelling label, flagged wherever it appears.
