Feature: Word lookup API contract

  Scenario Outline: A lookup needs a supported language and level
    When a client looks up "coffee" in <language> at <level>
    Then the API answers <status>
      Examples:
        | language                | level                    | status |
        | a supported language    | one of its levels        | 501    |
        | an unsupported language | any level (ignored)      | 422    |
        | a supported language    | a level it does not have | 422    |
        | a 17-character language | any level (ignored)      | 422    |
        | a supported language    | a 17-character level     | 422    |

  Scenario Outline: A query is 1 to 60 characters and not only spaces
    When a client looks up <query> in a supported language at one of its levels
    Then the API answers <status>
      Examples:
        | query             | status |
        | the word "coffee" | 501    |
        | an empty query    | 422    |
        | only spaces       | 422    |
        | 60 characters     | 501    |
        | 61 characters     | 422    |
        | 60 characters with spaces around them | 501 |
        | no query at all   | 422    |
