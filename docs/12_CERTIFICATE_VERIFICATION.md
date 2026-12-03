# QBF Intelligence Platform — Certificate Verification

## 🛡 Independent Verification Engine

The certificate verification engine (`certificates/checkers/certificate_verifier.py`) operates independently of solver execution.

### Verification Steps:
1. Parse original QDIMACS formula.
2. Inspect certificate assignment or trace artifact.
3. Check clause matrix satisfaction against partial variable assignments.
4. Calculate verification time and emit structured `VerificationResult`.
5. Store verification audit entry in `certificate_verifications` table.

### Decision Matrix:
- `TRUE` / `FALSE` + `VALID` Certificate → `ACCEPT`
- `TRUE` / `FALSE` + `INVALID` Certificate → `REJECT`
- `TRUE` / `FALSE` + `MISSING` Certificate → `UNVERIFIED`
- `TRUE` / `FALSE` + `NOT_SUPPORTED` → `UNVERIFIED`
