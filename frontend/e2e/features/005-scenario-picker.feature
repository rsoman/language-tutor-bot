Feature: Scenario picker

  Background:
    Given the learner has chosen "Examplish" at level "L1"
    And the scenarios on offer are the fake set

  Scenario: Without a scenario the chat offers one
    When the learner opens Conversation
    Then the scenario chip reads "Free conversation · Choose a scenario"

  Scenario: The scenario page groups scenarios
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the section "Recommended next" lists "Cafe scene"
    And the section "All L1 scenarios" lists "Cafe scene, Bakery scene"
    And the section "Stretch · L2" lists "Doctor scene"
    And the page says "1 of 2 L1 scenarios done"

  Scenario: A done scenario shows its last result
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the "Bakery scene" card shows "Done"
    And the "Bakery scene" card shows "Last time: 1 correction"

  @smoke
  Scenario: Picking a scenario starts a conversation in it
    When the learner opens Conversation
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    Then the address ends with "/conversation"
    And the scenario chip reads "Scenario: Cafe scene · Change"
    And the conversation was started with scenario "s-cafe"

  Scenario: The learner can go back to a free conversation
    When the learner opens Conversation
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    And the learner opens the scenario page
    And the learner picks "Free conversation"
    Then the scenario chip reads "Free conversation · Choose a scenario"

  Scenario: The Conversation tab stays current on the scenario page
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the "Conversation" mode tab is the current page

  Scenario: The chosen scenario stays while the learner switches modes
    When the learner opens Conversation
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    And the learner picks the "Grammar" mode tab
    And the learner picks the "Conversation" mode tab
    Then the scenario chip reads "Scenario: Cafe scene · Change"

  Scenario: On a phone the recommended scenarios scroll sideways
    Given the learner uses a phone-sized screen
    And every "L1" scenario on offer is recommended
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the "Recommended next" cards sit in one row that scrolls sideways

  Scenario: The learner can retry when scenarios fail to load
    Given the scenarios request fails once
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page shows "Couldn't load scenarios."
    When the learner picks "Try again"
    Then the section "Recommended next" lists "Cafe scene"

  Scenario: Without other-level scenarios there is no stretch section
    Given the scenarios on offer are only at "L1"
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page has no section "Stretch · L2"

  Scenario: Without a recommended scenario there is no recommended section
    Given no scenario on offer is recommended
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page has no section "Recommended next"

  Scenario: With no scenarios at the level the page says so
    Given no scenarios are on offer
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page shows "No scenarios for L1 yet."
    And the page does not say "0 of 0 L1 scenarios done"

  Scenario: When every scenario is done the count says so
    Given every "L1" scenario on offer is done
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page says "2 of 2 L1 scenarios done"

  Scenario: Changing the level clears the scenario
    When the learner opens Conversation
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    And the learner changes the level to "L2"
    Then the scenario chip reads "Free conversation · Choose a scenario"

  Scenario: Going back to the earlier level does not bring the scenario back
    When the learner opens Conversation
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    And the learner changes the level to "L2"
    And the learner changes the level to "L1"
    Then the scenario chip reads "Free conversation · Choose a scenario"

  Scenario: Changing the language clears the scenario
    When the learner opens Conversation
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    And the learner changes the language to "Samplese"
    Then the level "S1" is selected
    And the scenario chip reads "Free conversation · Choose a scenario"

  Scenario: With only stretch scenarios the page shows them under the empty message
    Given the scenarios on offer are only at "L2"
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page shows "No scenarios for L1 yet."
    And the section "Stretch · L2" lists "Doctor scene"

  Scenario: Picking a scenario mid-conversation replaces the conversation
    Given the tutor will reply "Reply line"
    When the learner opens Conversation
    And the learner sends "Hello there"
    And the learner opens the scenario page
    And the learner picks the scenario "Cafe scene"
    Then the chat does not show "Hello there"
    And the conversation was started with scenario "s-cafe"

  Scenario: The learner sees that scenarios are loading
    Given the scenarios request is slow
    When the learner opens Conversation
    And the learner opens the scenario page
    Then the page shows "Loading scenarios…"

  Scenario: A lower level is never shown as a stretch
    Given at level "L2" the API also sends "Cafe scene" at "L1"
    When the learner opens Conversation
    And the learner changes the level to "L2"
    And the learner opens the scenario page
    Then the page has no section "Stretch · L1"
    And the page does not list "Cafe scene"
