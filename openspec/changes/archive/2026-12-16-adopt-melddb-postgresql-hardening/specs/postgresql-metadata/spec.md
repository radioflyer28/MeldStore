# Spec Delta

## ADDED Requirements

### Requirement: PostgreSQL qualification verifies the selected provider

MeldStore's PostgreSQL qualification runner SHALL verify that the installed
MeldDB Git commit matches the exact revision selected for this checkout before
starting disposable services. It MUST reject missing, invalid or mismatched
revision evidence without qualifying the deployment. It SHALL report the
verified revision alongside the scope actually exercised.

#### Scenario: Installed provider cannot be verified

- **WHEN** provider-only or integrated qualification starts with missing or malformed Git provenance or a different commit
- **THEN** the runner fails before starting PostgreSQL or object storage
- **AND** it reports a provider identity error without exposing connection details or claiming success

#### Scenario: Exact revision is installed

- **WHEN** the verified commit matches and a provider-only transaction test passes
- **THEN** the report identifies that revision and limits the result to the provider and catalog tests

#### Scenario: Integrated run is interrupted

- **WHEN** the revision matches but an integrated test fails during publication recovery, integrity verification or refusal to overwrite an occupied destination
- **THEN** the runner withholds a passing deployment result even if the explicit transaction tests succeeded
