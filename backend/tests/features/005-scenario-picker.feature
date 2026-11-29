Feature: Scenarios API contract

  Scenario Outline: Scenarios need a supported language and level
    When a client lists scenarios in <language> at <level>
    Then the API answers <status>
      Examples:
        | language                | level                    | status |
        | a supported language    | one of its levels        | 501    |
        | an unsupported language | any level (ignored)      | 422    |
        | a supported language    | a level it does not have | 422    |
        | a supported language    | no level at all          | 422    |

  Scenario: A conversation can start in a scenario
    When a client starts a conversation in a supported language at one of its levels with scenario "s-cafe"
    Then the API answers 501

  Scenario Outline: A scenario id is 1 to 64 characters
    When a client starts a conversation in a supported language at one of its levels with a scenario id of <length> characters
    Then the API answers <status>
      Examples:
        | length | status |
        | 64     | 501    |
        | 65     | 422    |
        | 0      | 422    |
