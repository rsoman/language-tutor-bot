Feature: Steps wait for the owner's gates
  Spec 014 AC8, AC12 and AC24: tests start only after the owner approves the ACs, code starts only
  after the test review has no open blocking finding, and only the owner's commands count.
  Plan checks C12, C24 and C43. The harness checks these before Claude runs, so no agent can skip them.

  Background:
    Given the example project on PR 7 with head "abc1234"
    And Claude finishes the run with 12 turns in 90 seconds using two models

  @AC8
  Scenario: C12 Tests do not start before the owner approves the ACs
    When the owner runs "harness-step tests 7"
    Then the command fails
    And Claude did not run
    And the refusal mentions "/approve-spec"

  @AC8
  Scenario: C12 Tests start once the owner approved the ACs
    Given "the-owner" commented "/approve-spec"
    When the owner runs "harness-step tests 7"
    Then Claude ran "/tests 7" with role "engineer"

  @AC24
  Scenario: C43 An approval from anyone but the owner is ignored, and the step says so
    Given "someone-else" commented "/approve-spec"
    When the owner runs "harness-step tests 7"
    Then the command fails
    And Claude did not run
    And the refusal mentions "ignored /approve-spec from someone-else"

  @AC12
  Scenario: C24 Code does not start while a blocking test finding is open
    Given the ledger has an open blocking test finding "T1"
    When the owner runs "harness-step implement 7"
    Then the command fails
    And Claude did not run
    And the refusal mentions "T1"

  @AC12
  Scenario: C24 Code starts when no blocking test finding is open
    Given the ledger has no open blocking test finding
    When the owner runs "harness-step implement 7"
    Then Claude ran "/implement 7" with role "engineer"
