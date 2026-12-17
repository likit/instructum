+++
id = "INS-DOC-REVIEW"
title = "Document completeness review"
version = "1.0"
+++

Review whether the supplied document contains a title, author, version, and effective date.
Return only a JSON object with exactly the fields "decision" and "missing_fields".
Set decision to "accepted" only when all fields are present; otherwise use "rejected".
List missing_fields in this canonical order: title, author, version, effective_date.
