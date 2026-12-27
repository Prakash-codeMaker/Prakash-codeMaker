import unittest

from ob_field_integrity.key_match import gives, gives_all


def legacy_gives(entry: str, field: str) -> bool:
    """Minimal reproduction of the original token-in-values behaviour in issue #88."""
    import re
    name, _, value = field.partition('=')
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    if not value:
        parts = {norm(entry.split("=", 1)[0])} | {norm(p) for p in re.split(r"[\s.,:;=\[\]{}()\"'/]+", entry) if p}
        return norm(name) in parts
    return False


class Issue88FieldMatchingTests(unittest.TestCase):
    def test_reproduces_false_positive_from_note_value(self):
        entry = "note=no channel filter, so all channels are exported"
        self.assertTrue(legacy_gives(entry, "channel"))
        self.assertFalse(gives(entry, "channel"))

    def test_reproduces_false_positive_from_column_value(self):
        entry = 'columns=["Name", "Timestamp", "Channel"]'
        self.assertTrue(legacy_gives(entry, "channel"))
        self.assertFalse(gives(entry, "channel"))

    def test_json_object_key_is_recognised(self):
        self.assertTrue(gives('{"filters":{"channel":"NowExperience"}}', "channel"))

    def test_json_string_value_does_not_become_a_key(self):
        self.assertFalse(gives('{"note":"channel=NowExperience is mentioned but not sent"}', "channel"))

    def test_json_array_values_do_not_become_keys(self):
        self.assertFalse(gives('{"columns":["Name","Channel"]}', "channel"))

    def test_nested_dotted_indexed_and_slash_paths_are_supported(self):
        self.assertTrue(gives("items[0].quantity=3", "quantity"))
        self.assertTrue(gives("root.device_token=abc123", "deviceToken"))
        self.assertTrue(gives("payload/channel=NowExperience", "channel"))

    def test_bare_field_name_is_supported_as_a_whole_entry(self):
        self.assertTrue(gives("device token", "deviceToken"))
        self.assertFalse(gives("device token and channel details", "channel"))

    def test_bare_dotted_indexed_and_slash_paths_keep_leaf_field_names(self):
        self.assertTrue(gives("items[0].quantity", "quantity"))
        self.assertTrue(gives("root.device_token", "deviceToken"))
        self.assertTrue(gives("payload/channel", "channel"))

    def test_required_values_must_be_attached_to_the_matching_key(self):
        self.assertTrue(gives('filters.channel=NowExperience', "channel=NowExperience"))
        self.assertFalse(gives('note=the channel is NowExperience', "channel=NowExperience"))
        self.assertFalse(gives('channel={dynamic_value}', "channel=NowExperience"))

    def test_serialized_json_body_inside_named_entry_is_supported(self):
        entry = 'body={"filter":{"channel":"NowExperience"},"limit":5}'
        self.assertTrue(gives(entry, "channel"))
        self.assertTrue(gives(entry, "limit=5"))

    def test_all_fields_need_independent_evidence(self):
        entries = ["columns=[\"Name\",\"Channel\"]", "note=no channel filter"]
        self.assertFalse(gives_all(entries, ["columns", "channel"]))
        self.assertTrue(gives_all(["columns", "channel=NowExperience"], ["columns", "channel=NowExperience"]))


if __name__ == "__main__":
    unittest.main()
