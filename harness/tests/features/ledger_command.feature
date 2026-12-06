Feature: Agents change the ledger only through the harness command
  Spec 014 AC19, AC20, AC21 and AC22. Plan checks C63, C64, C65, C69 to C71.

  Background:
    Given the example project on PR 7 with head "abc1234"

  @AC19
  Scenario: C65 Findings are admitted before they are saved
    When the reviewer adds a blocking finding "R1" citing no rule
    Then the saved ledger shows "R1" as non-blocking

  @AC22
  Scenario: C64 Adding findings twice keeps one ledger comment
    When the reviewer adds a blocking finding "R1" citing "AC3"
    And the reviewer adds a blocking finding "R2" citing "AC4"
    Then PR 7 has 1 ledger comment with 2 findings

  @AC22
  Scenario: C63 A refused move changes nothing and fails the command
    Given the reviewer added a blocking finding "R1" citing "AC3"
    When the engineer moves "R1" to "resolved"
    Then the command fails
    And the saved ledger shows "R1" as "open"

  @AC21
  Scenario: C71 A finding that repeats a resolved one stops the loop
    Given the ledger has "R1" citing "AC3" on "app.py" line 10, resolved
    When the reviewer adds a blocking finding "R2" citing "AC3" on "app.py" line 10
    Then PR 7 is labelled "ai:stuck"
    And PR 7 has a comment mentioning "repeats R1"
