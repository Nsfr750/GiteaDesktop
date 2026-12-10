"""Test dei componenti non-GUI di Gitea Desktop (helper e parsing)."""

import main
import update


class TestParseHunks:
    DIFF = (
        "diff --git a/f.txt b/f.txt\n"
        "index 111..222 100644\n"
        "--- a/f.txt\n"
        "+++ b/f.txt\n"
        "@@ -1,3 +1,3 @@\n"
        " a\n"
        "-b\n"
        "+B\n"
        " c\n"
        "@@ -10,2 +10,2 @@\n"
        " x\n"
        "-y\n"
        "+Y\n"
    )

    def test_splits_header_and_hunks(self):
        header, hunks = main.parse_hunks(self.DIFF)
        assert "diff --git" in header
        assert "+++" in header
        assert len(hunks) == 2
        assert all(h.startswith("@@") for h in hunks)

    def test_reassembled_patch_is_valid(self):
        header, hunks = main.parse_hunks(self.DIFF)
        assert header + "".join(hunks) == self.DIFF

    def test_empty_diff(self):
        assert main.parse_hunks("") == ("", [])

    def test_diff_without_hunks(self):
        header, hunks = main.parse_hunks("diff --git a b\nbinary files\n")
        assert hunks == []
        assert "binary" in header


class TestIsImage:
    def test_image_extensions(self):
        for ext in ("png", "jpg", "jpeg", "gif", "bmp", "webp", "svg", "ico"):
            assert main.is_image(f"foto.{ext}")
            assert main.is_image(f"foto.{ext.upper()}")

    def test_non_image(self):
        for name in ("a.txt", "a.py", "a", "a.png.txt"):
            assert not main.is_image(name)


class TestParseRemote:
    def test_https(self):
        assert main.parse_remote("https://git.example.com/u/r.git") == ("u", "r")

    def test_https_no_suffix(self):
        assert main.parse_remote("https://git.example.com/u/r") == ("u", "r")

    def test_ssh(self):
        assert main.parse_remote("git@git.example.com:u/r.git") == ("u", "r")

    def test_nested_group(self):
        assert main.parse_remote("https://git.example.com/g/sub/r.git") == ("sub", "r")

    def test_invalid(self):
        assert main.parse_remote("non un url") is None


class TestVersions:
    def test_parse_version(self):
        assert update.parse_version("v1.2.3") == (1, 2, 3)
        assert update.parse_version("2.0.0-beta") == (2, 0, 0)
        assert update.parse_version("") == (0,)

    def test_is_newer(self):
        assert update.is_newer("v2.0.0", "1.0.0")
        assert update.is_newer("v1.0.1", "1.0.0")
        assert not update.is_newer("v1.0.0", "1.0.0")
        assert not update.is_newer("v0.9.9", "1.0.0")


class TestLanguageManager:
    def test_italian_fallback(self):
        from lang.language_manager import LanguageManager
        lm = LanguageManager("it")
        assert lm.t("Modifiche") == "Modifiche"

    def test_english(self):
        from lang.language_manager import LanguageManager
        lm = LanguageManager("en")
        assert lm.t("Modifiche") == "Changes"

    def test_unknown_key_returns_key(self):
        from lang.language_manager import LanguageManager
        lm = LanguageManager("en")
        assert lm.t("Chiave inesistente") == "Chiave inesistente"

    def test_format_kwargs(self):
        from lang.language_manager import LanguageManager
        lm = LanguageManager("en")
        assert "abc" in lm.t("Commit su {br}", br="abc")

    def test_unknown_language_falls_back(self):
        from lang.language_manager import LanguageManager
        assert LanguageManager("xx").language == "it"
