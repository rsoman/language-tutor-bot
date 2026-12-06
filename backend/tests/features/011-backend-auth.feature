Feature: Backend auth

  Background:
    Given the auth service publishes the key "key-1"

  # Positive

  @smoke
  Scenario: A signed-in learner sees who they are
    Given the learner has a valid token
    When the learner calls GET /me
    Then the response status is 200
    And the response has id "user-1" and email "learner@example.com"

  Scenario: A token without an email still signs the learner in
    Given the learner has a valid token without an email
    When the learner calls GET /me
    Then the response status is 200
    And the response has id "user-1" and no email

  Scenario: A token meant for several audiences, ours among them, is accepted
    Given the learner has a valid token whose audience is a list that includes the service
    When the learner calls GET /me
    Then the response status is 200

  Scenario Outline: Signed-in calls reach the stubs, which still answer 501
    Given the learner has a valid token
    When the learner calls <route> with valid input
    Then the response status is 501

    Examples:
      | route                                       |
      | POST /conversations                         |
      | POST /conversations/{conversation_id}/turns |
      | GET /words/lookup                           |
      | GET /scenarios                              |
      | GET /grammar/topics                         |

  Scenario Outline: Public routes need no token
    Given the learner has no token
    When the learner calls <route>
    Then the response status is 200

    Examples:
      | route          |
      | GET /health    |
      | GET /languages |

  Scenario: A token signed with a newly published key is accepted
    Given the auth service also publishes the key "key-2" after the backend cached its keys
    And the learner has a valid token signed with "key-2"
    When the learner calls GET /me
    Then the response status is 200

  # Negative

  Scenario Outline: Protected routes refuse a call without a token
    Given the learner has no token
    When the learner calls <route> with valid input
    Then the response status is 401
    And the response says "Not signed in"
    And the response asks for a Bearer token

    Examples:
      | route                                       |
      | GET /me                                     |
      | POST /conversations                         |
      | POST /conversations/{conversation_id}/turns |
      | GET /words/lookup                           |
      | GET /scenarios                              |
      | GET /grammar/topics                         |

  Scenario Outline: A bad token is refused with the same answer
    Given the learner has a token that <problem>
    When the learner calls GET /me
    Then the response status is 401
    And the response says "Not signed in"

    Examples:
      | problem                                      |
      | expired a minute ago                         |
      | was issued by another auth service           |
      | is meant for another audience                |
      | is meant for a list of other audiences       |
      | is signed with a key the service never published |
      | has a changed payload after signing          |
      | uses algorithm "none"                        |
      | uses algorithm "HS256" with the public key as secret |
      | has no subject                               |
      | is not a JWT at all                          |

  Scenario Outline: A malformed Authorization header is refused
    Given the learner sends the Authorization header "<header>"
    When the learner calls GET /me
    Then the response status is 401

    Examples:
      | header                    |
      | Basic dXNlcjpwYXNz        |
      | Bearer                    |
      | Bearer <valid> <valid>    |
      | <valid>                   |

  Scenario: A token in the query string is ignored
    Given the learner has a valid token
    When the learner calls GET /me with the token in the query string and no header
    Then the response status is 401

  Scenario: A token in a cookie is ignored
    Given the learner has a valid token
    When the learner calls GET /me with the token in a cookie and no header
    Then the response status is 401

  Scenario: The auth service cannot be reached before any key is cached
    Given the auth service cannot be reached
    And the backend has no cached keys
    And the learner has a valid token
    When the learner calls GET /me
    Then the response status is 503
    And the response says "Sign-in check unavailable"

  Scenario: Before any key is cached, a failed fetch is retried at most every 10 seconds
    Given the auth service cannot be reached
    And the backend has no cached keys
    And the learner has a valid token
    When the learner calls GET /me 5 times within 5 seconds
    Then every response status is 503
    And the backend tried to fetch the keys once

  Scenario: Without a token, bad input still gets 401 and not 422
    Given the learner has no token
    When the learner calls POST /conversations with an unsupported language
    Then the response status is 401

  # Edge cases

  Scenario: A token within the allowed clock skew is accepted
    Given the learner has a valid token that expired 20 seconds ago
    When the learner calls GET /me
    Then the response status is 200

  Scenario: A token just past the allowed clock skew is refused
    Given the learner has a valid token that expired 31 seconds ago
    When the learner calls GET /me
    Then the response status is 401

  Scenario: A token that is not valid yet is refused
    Given the learner has a valid token that becomes valid in 5 minutes
    When the learner calls GET /me
    Then the response status is 401

  Scenario: The Bearer scheme is read regardless of case
    Given the learner sends a valid token with the scheme "bearer"
    When the learner calls GET /me
    Then the response status is 200

  Scenario: Unknown key ids do not make the backend fetch keys on every call
    Given the backend has cached its keys
    When the learner calls GET /me 5 times with tokens signed by unknown keys within a minute
    Then every response status is 401
    And the backend fetched the keys again at most once

  Scenario: Cached keys keep working when the auth service goes down
    Given the backend has cached its keys
    And the auth service cannot be reached
    And the learner has a valid token
    When the learner calls GET /me
    Then the response status is 200

  Scenario: An unknown key is refused when the key refetch fails
    Given the backend has cached its keys
    And the auth service cannot be reached
    And the learner has a token signed with a key the backend has not cached
    When the learner calls GET /me
    Then the response status is 401

  Scenario: Keys older than an hour are refreshed
    Given the backend cached its keys more than an hour ago
    And the auth service no longer publishes the key "key-1"
    And the learner has a valid token
    When the learner calls GET /me
    Then the response status is 401

  Scenario: While the auth service is down, old keys are retried at most once a minute
    Given the backend cached its keys more than an hour ago
    And the auth service cannot be reached
    And the learner has a valid token
    When the learner calls GET /me 5 times within a minute
    Then every response status is 200
    And the backend fetched the keys again at most once

  Scenario: A new route is protected unless it is on the public list
    Given the app has a route that is not on the public list
    When the learner calls it without a token
    Then the response status is 401
