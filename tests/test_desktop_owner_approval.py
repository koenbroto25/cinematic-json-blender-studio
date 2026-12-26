from __future__ import annotations

import unittest

from cinematic_studio.ui.desktop import StudioWindow


class DesktopOwnerApprovalTests(unittest.TestCase):
    def setUp(self):
        self.host = StudioWindow.__new__(StudioWindow)
        self.host._owner_grants = {}

    def test_approval_is_scoped_and_consumed_once(self):
        grant = self.host._issue_owner_approval("patch.apply", "patch-1")
        self.assertTrue(self.host._verify_owner_approval(grant))
        self.assertFalse(self.host._verify_owner_approval(grant))

    def test_modified_or_cross_scope_grants_are_rejected(self):
        grant = self.host._issue_owner_approval("asset.install", "asset-1:1.0.0")
        forged = dict(grant, resource="asset-2:1.0.0")
        self.assertFalse(self.host._verify_owner_approval(forged))
        self.assertFalse(self.host._verify_owner_approval(grant))

    def test_approval_tokens_are_not_reusable_across_actions(self):
        grant = self.host._issue_owner_approval("patch.rollback", "patch-2")
        forged = dict(grant, action="patch.apply")
        self.assertFalse(self.host._verify_owner_approval(forged))


if __name__ == "__main__":
    unittest.main()
