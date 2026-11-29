Feature: Word help

  Background:
    Given the learner has chosen "Examplish" at level "L1"
    And the dictionary knows "coffee" as "the-coffee", a "noun" with "gender" "neuter" and "plural" "the-coffees"
    When the learner opens Conversation

  Scenario: Word help opens from the message box
    When the learner opens word help
    Then the word help panel is shown
    And the word help input has focus

  @smoke
  Scenario: Looking up a word shows its translation, features and example
    When the learner opens word help
    And the learner looks up "coffee"
    Then the word help shows "the-coffee"
    And the word help shows "noun · gender: neuter · plural: the-coffees"
    And the word help shows "Example sentence."
    And the word help shows "Example translation."

  Scenario: The found word goes into the message
    When the learner types "I want"
    And the learner opens word help
    And the learner looks up "coffee"
    And the learner inserts the word into the message
    Then the message box contains "I want the-coffee"
    And the word help panel is not shown

  Scenario: Escape closes word help
    When the learner opens word help
    And the learner presses Escape
    Then the word help panel is not shown
    And the word help button has focus

  Scenario: On a phone word help is a bottom sheet
    Given the learner uses a phone-sized screen
    When the learner opens word help
    Then the word help panel spans the width of the screen
    And the word help panel sits just above the tab bar

  Scenario: The close button closes word help
    When the learner opens word help
    And the learner picks "Close word help"
    Then the word help panel is not shown
    And the word help button has focus

  Scenario: The word help button also closes word help
    When the learner opens word help
    And the learner picks the word help button
    Then the word help panel is not shown

  Scenario: Pressing Enter looks up the word
    When the learner opens word help
    And the learner types "coffee" in word help
    And the learner presses Enter
    Then the word help shows "the-coffee"

  Scenario: After inserting a word the learner keeps typing in the message box
    When the learner opens word help
    And the learner looks up "coffee"
    And the learner inserts the word into the message
    Then the message box has focus

  Scenario: A word the dictionary does not know
    When the learner opens word help
    And the learner looks up "blorp"
    Then the word help shows 'No match for "blorp".'

  Scenario: The learner can retry a failed lookup
    Given the word lookup will fail once
    When the learner opens word help
    And the learner looks up "coffee"
    Then the word help shows "Couldn't look that up."
    When the learner picks "Try again"
    Then the word help shows "the-coffee"

  Scenario: A word with no features or example shows only its headword
    Given the dictionary knows "blue" as "the-blue", an "adjective" with no features and no example
    When the learner opens word help
    And the learner looks up "blue"
    Then the word help shows "the-blue"
    And the word help shows "adjective"
    And the word help shows no example sentence

  Scenario: A word inserted into an empty message has no leading space
    When the learner opens word help
    And the learner looks up "coffee"
    And the learner inserts the word into the message
    Then the message box contains exactly "the-coffee"

  Scenario: A query of only spaces is not looked up
    When the learner opens word help
    And the learner looks up "   "
    Then no word lookup was sent

  Scenario: Spaces around a word are trimmed before the lookup
    When the learner opens word help
    And the learner looks up "  coffee  "
    Then the word lookup sent was "coffee"
    And the word help shows "the-coffee"

  Scenario: A slow answer for an earlier word is ignored
    Given the dictionary knows "tea" as "the-tea", a "noun" with "gender" "neuter" and "plural" "the-teas"
    And the dictionary answers "coffee" slowly
    When the learner opens word help
    And the learner looks up "coffee"
    And the learner looks up "tea"
    Then the word help shows "the-tea"
    And the word help does not show "the-coffee"

  Scenario: The learner sees that a lookup is running
    Given the dictionary answers "coffee" slowly
    When the learner opens word help
    And the learner looks up "coffee"
    Then the word help shows "Looking up…"

  Scenario: A word that would not fit in the message is not inserted
    When the learner types 495 characters
    And the learner opens word help
    And the learner looks up "coffee"
    Then the "Insert into my message" button in word help is disabled
    And the word help shows "Your message is too long to add this word."

  Scenario: Features keep the order the API sends them in
    Given the dictionary knows "tea" as "the-tea", a "noun" with "plural" "the-teas" and "gender" "neuter"
    When the learner opens word help
    And the learner looks up "tea"
    Then the word help shows "noun · plural: the-teas · gender: neuter"
