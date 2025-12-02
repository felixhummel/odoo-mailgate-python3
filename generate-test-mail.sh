#!/bin/bash
# shellcheck disable=SC2086
set -euo pipefail

from=$1
to=$2

subject="mail-generate-test-email $(date -Iseconds)"

cat <<EOF
From: $from
To: $to
Subject: $subject
Date: $(date -R)
Message-ID: <test-$(date +%s)@example.com>

This is a test email body.
It has multiple lines to test the mailgate functionality.

Line 1
Line 2
Line 3

--
Test Sender
EOF

echo "$subject" >&2
