Feature: Grammar topics

  Background:
    Given the learner has chosen "Examplish" at level "L1"
    And the grammar topics on offer are the fake set

  Scenario: The level's topics are listed
    When the learner opens Grammar
    Then the page shows the heading "L1 grammar topics"
    And the topics listed are "Topic one, Topic two, Topic three"

  Scenario: Each topic shows its progress
    When the learner opens Grammar
    Then the "Topic one" topic shows "Passed"
    And the "Topic one" topic shows "Learned 2× · best test 8/10"
    And the "Topic two" topic shows "Learned 1× · best test 5/10"
    And the "Topic three" topic shows "Not started"

  Scenario: A topic never learned offers Learn, a learned one Learn again
    When the learner opens Grammar
    Then the "Topic three" topic offers "Learn"
    And the "Topic one" topic offers "Learn again"

  Scenario: Select all passed and Clear
    When the learner opens Grammar
    And the learner ticks "Topic two"
    And the learner picks "Select all passed"
    Then only "Topic one" is ticked
    When the learner picks "Clear"
    Then no topic is ticked

  @smoke
  Scenario: Starting a combination test
    When the learner opens Grammar
    And the learner ticks "Topic one"
    And the learner ticks "Topic three"
    And the learner starts the combination test
    Then the address ends with "/grammar/test?topics=g-1,g-3"
    And the page shows the heading "Combination test"
    And the "Grammar" mode tab is the current page

  Scenario: On a phone the combination test bar sits above the tab bar
    Given the learner uses a phone-sized screen
    When the learner opens Grammar
    Then the combination test bar is just above the mode tabs

  Scenario: Learn opens the lesson page, which is not built yet
    When the learner opens Grammar
    And the learner picks "Learn" for "Topic three"
    Then the address ends with "/grammar/topics/g-3/lesson"
    And the page shows the heading "Lesson"
    And the page shows "This part is not built yet."
    And the "Grammar" mode tab is the current page

  Scenario: Test opens the topic test page, which is not built yet
    When the learner opens Grammar
    And the learner picks "Test" for "Topic one"
    Then the address ends with "/grammar/topics/g-1/test"
    And the page shows the heading "Test"
    And the "Grammar" mode tab is the current page

  Scenario: The combination test needs at least one topic
    When the learner opens Grammar
    Then the combination test action reads "Choose topics first" and is disabled
    When the learner ticks "Topic two"
    Then the combination test action reads "Start test · 1 topic"

  Scenario: The learner can retry when topics fail to load
    Given the grammar topics request fails once
    When the learner opens Grammar
    Then the page shows "Couldn't load grammar topics."
    When the learner picks "Try again"
    Then the topics listed are "Topic one, Topic two, Topic three"

  Scenario: The test action counts two topics in the plural
    When the learner opens Grammar
    And the learner ticks "Topic one"
    And the learner ticks "Topic two"
    Then the combination test action reads "Start test · 2 topics"

  Scenario: Changing the level clears the ticks
    When the learner opens Grammar
    And the learner ticks "Topic two"
    And the learner changes the level to "L2"
    Then no topic is ticked

  Scenario: With no topics at the level the page says so
    Given no grammar topics are on offer
    When the learner opens Grammar
    Then the page shows "No grammar topics for L1 yet."

  Scenario: Select all passed is disabled when no topic is passed
    Given no grammar topic on offer is passed
    When the learner opens Grammar
    Then "Select all passed" is disabled

  Scenario: On a phone the combination test bar holds only the buttons
    Given the learner uses a phone-sized screen
    When the learner opens Grammar
    Then the combination test bar holds only "Select all passed", "Clear" and the combination test action

  Scenario: The learner sees that topics are loading
    Given the grammar topics request is slow
    When the learner opens Grammar
    Then the page shows "Loading grammar topics…"

  Scenario: Changing the language clears the ticks
    When the learner opens Grammar
    And the learner ticks "Topic two"
    And the learner changes the language to "Samplese"
    And the learner changes the language to "Examplish"
    Then no topic is ticked

  Scenario: A topic learned but never tested says so
    Given "Topic two" has been learned 1× with no test yet
    When the learner opens Grammar
    Then the "Topic two" topic shows "Learned 1× · no test yet"

  Scenario: A topic tested but never learned shows its score
    Given "Topic three" has been tested 9/10 and passed without being learned
    When the learner opens Grammar
    Then the "Topic three" topic shows "Not learned yet · best test 9/10"
    And the "Topic three" topic shows "Passed"
    And the "Topic three" topic offers "Learn"

  Scenario: The combination test lists topics in list order, not tick order
    When the learner opens Grammar
    And the learner ticks "Topic three"
    And the learner ticks "Topic one"
    And the learner starts the combination test
    Then the address ends with "/grammar/test?topics=g-1,g-3"
