Feature: Login screens

  Background:
    Given an account "learner@example.com" with password "correct-horse-1" exists
    And the learner has chosen "Examplish" at level "L1"

  # Positive

  @smoke
  Scenario: Logging in with email and password opens the app
    Given the learner is signed out
    When the learner opens Conversation
    Then the login screen is shown
    When the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then the "Conversation" mode tab is the current page

  Scenario: Logging in returns to the screen the learner first asked for
    Given the learner is signed out
    When the learner opens the app at "/grammar"
    And the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then the "Grammar" mode tab is the current page

  Scenario: Creating an account signs the learner in
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner signs up with "new@example.com" and password "a-new-pass-9"
    Then the "Conversation" mode tab is the current page

  Scenario: Continuing with Google signs the learner in
    Given the learner is signed out
    When the learner opens Conversation
    And the learner continues with Google as "learner@example.com"
    Then the "Conversation" mode tab is the current page

  Scenario: Asking for a reset link
    Given the learner is signed out
    When the learner asks for a password reset link for "learner@example.com"
    Then the page says "If an account exists for l•••@example.com, we've sent a link to reset your password. It expires in 1 hour."

  Scenario: Setting a new password from the reset link logs the learner in
    Given the learner is signed out
    When the learner opens a valid password reset link
    And the learner sets the new password "brand-new-pass-7"
    And the learner logs in as "learner@example.com" with password "brand-new-pass-7"
    Then the "Conversation" mode tab is the current page

  Scenario: The account menu shows who is signed in and logs out
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the learner opens the account menu
    Then the account menu shows "learner@example.com"
    When the learner logs out
    Then the login screen is shown

  @smoke
  Scenario: After the session ends, logging in again keeps the learner where they were
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the learner types "Unsent words"
    And the session ends
    And the learner opens word help
    And the learner looks up "coffee"
    Then the session popup is shown
    When the learner logs in again in the popup with password "correct-horse-1"
    Then the session popup is not shown
    And the "Conversation" mode tab is the current page
    And the message box contains "Unsent words"

  Scenario: A message sent after the session ended is delivered after logging in again
    Given the learner is signed in as "learner@example.com"
    And the tutor will reply "Reply after login"
    When the learner opens Conversation
    And the session ends
    And the learner sends "Sent while signed out"
    And the learner logs in again in the popup with password "correct-horse-1"
    Then the tutor says "Reply after login"
    And the tutor received "Sent while signed out" once

  # Negative

  Scenario: A wrong password gets one general message
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "learner@example.com" with password "wrong-password"
    Then the page says "Email or password is incorrect."
    And the login screen is shown

  Scenario: An unknown email gets the same message
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "nobody@example.com" with password "correct-horse-1"
    Then the page says "Email or password is incorrect."

  Scenario: The sign-in service cannot be reached
    Given the learner is signed out
    And the sign-in service is down
    When the learner opens the login screen
    And the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then the page says "Couldn't reach the sign-in service. Try again."
    And the email field still holds "learner@example.com"

  Scenario: Signing up with an email that has an account shows the service's message
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner signs up with "learner@example.com" and password "a-new-pass-9"
    Then the page says "User already exists."

  Scenario: Sign-up passwords that do not match are not sent
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner fills the sign-up form with "new@example.com", password "a-new-pass-9" and "a-new-pass-8"
    And the learner presses "Create account"
    Then the page says "Passwords don't match."
    And no sign-up request was sent

  Scenario: A sign-up password shorter than 8 characters is not sent
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner fills the sign-up form with "new@example.com", password "short1" and "short1"
    And the learner presses "Create account"
    Then the page says "Use at least 8 characters."
    And no sign-up request was sent

  Scenario: An expired reset link asks for a new one
    Given the learner is signed out
    When the learner opens an expired password reset link
    And the learner sets the new password "brand-new-pass-7"
    Then the page says "This reset link has expired or was already used."
    And a link "Ask for a new link" is shown

  Scenario: Logging in as someone else in the popup starts fresh
    Given the learner is signed in as "learner@example.com"
    And an account "other@example.com" with password "other-pass-123" exists
    When the learner opens Conversation
    And the learner types "Not for the other learner"
    And the session ends
    And the learner opens word help
    And the learner looks up "coffee"
    And the learner logs in in the popup as "other@example.com" with password "other-pass-123"
    Then the session popup is not shown
    And the "Conversation" mode tab is the current page
    And the message box is empty

  Scenario: The session popup cannot be closed with Escape
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the session ends
    And the learner sends "Hello"
    And the learner presses Escape
    Then the session popup is shown

  Scenario Outline: A signed-in learner skips the login screens
    Given the learner is signed in as "learner@example.com"
    When the learner opens the <screen> screen
    Then the "Conversation" mode tab is the current page

    Examples:
      | screen  |
      | login   |
      | sign-up |

  Scenario: A signed-in learner can still ask for a reset link
    Given the learner is signed in as "learner@example.com"
    When the learner opens the forgot-password screen
    And the learner sends a reset link to "learner@example.com"
    Then the page says "If an account exists for l•••@example.com, we've sent a link to reset your password. It expires in 1 hour."

  Scenario: Continuing with Google in the session popup keeps the learner where they were
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the session ends
    And the learner sends "Hello"
    And the learner continues with Google as "learner@example.com" in the popup
    Then the session popup is not shown
    And the "Conversation" mode tab is the current page

  # Edge cases

  Scenario: Pressing Log in twice sends one request
    Given the learner is signed out
    And the sign-in service is slow
    When the learner opens the login screen
    And the learner fills in "learner@example.com" and "correct-horse-1"
    And the learner presses "Log in" twice
    Then one sign-in request was sent
    And the button "Logging in…" is shown

  Scenario: An empty login form sends nothing
    Given the learner is signed out
    When the learner opens the login screen
    And the learner presses "Log in"
    Then the page says "Enter your email and password."
    And no sign-in request was sent

  Scenario: Spaces around the email are ignored
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "  learner@example.com  " with password "correct-horse-1"
    Then the "Conversation" mode tab is the current page

  Scenario: Two calls failing at once open one popup and both run again
    Given the learner is signed in as "learner@example.com"
    And the tutor will reply "Reply after login"
    When the learner opens Conversation
    And the learner opens word help
    And the session ends
    And the learner looks up "coffee" and sends "First" at the same time
    Then exactly one session popup is shown
    When the learner logs in again in the popup with password "correct-horse-1"
    Then the tutor says "Reply after login"
    And the tutor received "First" once
    And the dictionary received "coffee" once

  Scenario: On a phone the login screen is a centred card
    Given the learner is signed out
    And the learner uses a phone-sized screen
    When the learner opens the login screen
    Then the side panel is not shown
    And the login form is centred

  Scenario: No sign-in token is kept in browser storage
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then no sign-in token is in localStorage or sessionStorage
