Feature: Grammar topics API contract

  Scenario Outline: Topics need a supported language and level
    When a client lists grammar topics in <language> at <level>
    Then the API answers <status>
      Examples:
        | language                | level                    | status |
        | a supported language    | one of its levels        | 501    |
        | an unsupported language | any level (ignored)      | 422    |
        | a supported language    | a level it does not have | 422    |
        | a supported language    | no level at all          | 422    |
        | no language at all      | one of its levels        | 422    |
        | a 17-character language | any level (ignored)      | 422    |
        | a supported language    | a 17-character level     | 422    |
