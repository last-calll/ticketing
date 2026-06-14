# Standardized Ticket History Event JSON Formats

This document specifies the generic and consistent JSON structures for the `event_payload` column in `ticket_history`.

---

## 1. TICKET_CREATED (ID: 1)
- **Description**: Logged when a ticket is created.
- **Payload Format**:
  ```json
  {
    "vehicle_id": 1,
    "driver_id": 12,
    "ticket_category_id": 2,
    "priority_level_id": 3,
    "status_id": 1,
    "ai_suggestion": "Check electrical connection under driver cabin.",
    "source": "TELEGRAM"
  }
  ```

---

## 2. STATUS_CHANGED (ID: 2)
- **Description**: Logged when a ticket's workflow status transitions.
- **Payload Format**:
  ```json
  {
    "old_status_id": 1,
    "new_status_id": 2
  }
  ```

---

## 3. COMMENT_ADDED (ID: 3)
- **Description**: Logged when a worklog comment is added to a ticket.
- **Payload Format**:
  ```json
  {
    "comment_id": 4,
    "body": "Replaced the loose wiring harness."
  }
  ```

---

## 4. ASSIGNED (ID: 4)
- **Description**: Logged when operator assignments change.
- **Payload Format**:
  ```json
  {
    "field": "operator_id",
    "old_staff_id": null,
    "new_staff_id": 3
  }
  ```

---

## 5. COMMENT_DELETED (ID: 5)
- **Description**: Logged when a comment is deleted.
- **Payload Format**:
  ```json
  {
    "comment_id": 4,
    "body": "Replaced the loose wiring harness."
  }
  ```

---

## 6. TICKET_MODIFIED (ID: 6)
- **Description**: Logged when other details/fields of a ticket are modified.
- **Payload Format**:
  ```json
  {
    "updates": {
      "priority_level_id": {
        "old": 3,
        "new": 4
      },
      "ticket_category_id": {
        "old": 1,
        "new": 2
      }
    }
  }
  ```
