import unittest

from ob_field_integrity.upstream_patch import gives, gives_all


class UpstreamPatchCompatibilityTests(unittest.TestCase):
    def test_issue_88_note_value_does_not_count_as_channel_key(self):
        self.assertFalse(gives("note=no channel filter, so all channels are exported", "channel"))

    def test_issue_88_column_list_value_does_not_count_as_channel_key(self):
        self.assertFalse(gives('columns=["Name", "Timestamp", "Channel"]', "channel"))

    def test_issue_88_real_channel_key_is_still_recognised(self):
        self.assertTrue(gives("channel=NowExperience", "channel"))

    def test_public_successfactors_top_query_field_is_preserved(self):
        self.assertTrue(gives("$top=1", "$top=1"))
        self.assertFalse(gives("$top=2", "$top=1"))

    def test_public_service_now_required_fixed_values_are_preserved(self):
        self.assertTrue(gives("from_date=2025-01-01T00:00:00", "from_date=2025-01-01"))
        self.assertTrue(gives("name_filter=click", "name_filter=click"))
        self.assertFalse(gives("name_filter=doubleclick", "name_filter=click"))

    def test_public_genesys_bare_keys_with_placeholders_are_preserved(self):
        self.assertTrue(gives("pageSize={pageSize}", "pageSize"))
        self.assertTrue(gives("pageNumber={pageNumber}", "pageNumber"))
        self.assertTrue(gives("sortOrder={sortOrder}", "sortOrder"))

    def test_nested_structured_json_key_is_recognised(self):
        self.assertTrue(gives('{"filters":{"channel":"NowExperience"}}', "channel"))
        self.assertTrue(gives('body={"filters":{"channel":"NowExperience"}}', "channel"))

    def test_value_string_that_mentions_key_and_value_is_not_promoted(self):
        self.assertFalse(gives('{"note":"channel=NowExperience is only mentioned here"}', "channel"))

    def test_dotted_indexed_and_slashed_bare_keys_are_supported(self):
        self.assertTrue(gives("items[0].quantity", "quantity"))
        self.assertTrue(gives("root.device_token", "deviceToken"))
        self.assertTrue(gives("payload/channel", "channel"))

    def test_array_values_are_not_keys(self):
        self.assertFalse(gives('{"columns":["Name","Timestamp","Channel"]}', "channel"))

    def test_all_required_fields_must_be_present(self):
        self.assertFalse(gives_all([
            "columns=[\"Name\",\"Channel\"]",
            "note=no channel filter",
        ], ["columns", "channel"]))
        self.assertTrue(gives_all([
            "columns=[\"Name\",\"Timestamp\"]",
            "channel=NowExperience",
        ], ["columns", "channel=NowExperience"]))


if __name__ == "__main__":
    unittest.main()
