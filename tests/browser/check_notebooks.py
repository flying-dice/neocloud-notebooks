"""Notebooks acceptance checks through the release UI on Chromium and WebKit."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from workspace import LONG_NOTE, LONG_TITLE, Workspace, serve


class BrowserChecks(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.url = self.enterContext(serve(options.public_dir, self.workspace))
        context = browser.new_context(locale="en-US", timezone_id="UTC", has_touch=True,
                                      reduced_motion="reduce")
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.clock.set_fixed_time(datetime(2026, 12, 3, 12, tzinfo=timezone.utc))
        self.page.set_default_timeout(4500)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("response", lambda response: self.errors.append(f"{response.status} {response.url}")
                     if response.status >= 400 and "/api/" not in response.url else None)
        origin = re.escape(f"http://{urlsplit(self.url).netloc}/")
        context.route(re.compile(rf"^(?!{origin})https?://"), self.reject_external)
        self.detail = self.page.get_by_test_id("note-pane")
        self.notes = self.page.get_by_test_id("notes-pane")
        self.library = self.page.get_by_test_id("library-pane")
        self.draft = self.page.get_by_role("textbox", name="Markdown text")
        self.search = self.page.get_by_role("searchbox", name="Find a note")

    def tearDown(self):
        self.assertEqual(self.errors + self.workspace.unexpected, [],
                         "Browser errors, missing assets, or unexpected HTTP requests")

    def reject_external(self, route):
        self.errors.append(f"External asset: {route.request.url}")
        route.abort()

    def open(self, width=1032, height=940, theme="light", *, slashless=False, ready=True):
        self.page.set_viewport_size(dict(width=width, height=height))
        self.page.emulate_media(color_scheme=theme)
        self.page.goto(self.url if slashless else self.url + "/")
        if ready:
            if width < 700:
                expect(self.library).to_be_visible()
                self.control("All Notes", self.library).tap()
            expect(self.row("Launch plan")).to_be_visible()

    def control(self, name, scope=None):
        scope = self.page if scope is None else scope
        return (scope.get_by_role("button", name=name, exact=True)
                .or_(scope.get_by_role("link", name=name, exact=True))).filter(visible=True)

    def row(self, title):
        name = re.compile("^" + re.escape(title) + r"(?:\s|$)")
        return (self.notes.get_by_role("link", name=name)
                .or_(self.notes.get_by_role("button", name=name))).filter(visible=True)

    def heading(self, title):
        return self.detail.get_by_role("heading", name=title, exact=True)

    def list_menu(self, name):
        # From 900 up the iPad card's list bar has only New Note: the notes actions are in the Notebooks pane's More.
        actions = self.page.get_by_test_id("list-actions")
        (actions if actions.is_visible() else self.page.get_by_test_id("library-actions")).tap()
        self.control(name, self.page.get_by_test_id("dialog")).tap()

    def reveal_search(self):
        # From 700 up the window uses the iPad card's list, which has no search field: search opens from Find a note.
        if not self.search.is_visible():
            self.list_menu("Find a note")
        expect(self.search).to_be_visible()

    def toggle_bookmark(self, name="Bookmark"):
        # The iPhone card's star is in the Note bar; the iPad card's Note bar has only More, which holds Bookmark.
        star = self.page.get_by_test_id("bookmark")
        if star.is_visible():
            expect(star).to_have_accessible_name(name)
            star.tap()
        else:
            self.page.get_by_test_id("note-actions").tap()
            self.control(name, self.page.get_by_test_id("dialog")).tap()

    def open_today(self):
        # The iPad composition keeps Today's Note in the list menu rather than the Library.
        today = self.control("Today’s Note", self.library)
        if today.count():
            today.tap()
        else:
            self.list_menu("Today’s Note")

    def assert_no_overflow(self):
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"),
                             self.page.viewport_size["width"])

    def test_library_focus_survives_expanding_a_populated_workspace(self):
        opener = self.page.get_by_test_id("sidebar-toggle")
        back = self.page.get_by_test_id("library-back")
        title = self.page.get_by_test_id("notes-list-title")
        for open_library in (False, True):
            with self.subTest(open_library=open_library):
                self.open(834, 1194)
                if open_library:
                    opener.press("Enter")
                else:
                    opener.press("Tab")
                    opener.focus()
                control = back if open_library else opener
                expect(control).to_be_focused()
                self.page.set_viewport_size(dict(width=1032, height=1376))
                expect(control).to_be_hidden()
                expect(title).to_be_focused()
                self.page.keyboard.press("Tab")
                expect(self.page.get_by_test_id("new-note")).to_be_focused()

    def test_selected_note_keeps_focus_when_compact_back_disappears(self):
        for width in (834, 1032):
            with self.subTest(width=width):
                self.open(402, 874)
                self.row("Launch plan").press("Enter")
                back = self.page.get_by_test_id("note-back")
                back.focus()
                expect(back).to_be_focused()
                self.page.set_viewport_size(dict(width=width, height=1194))
                expect(back).to_be_hidden()
                expect(self.heading("Launch plan")).to_be_focused()

    def test_adaptive_shell_under_the_slashless_mount(self):
        for width, height in ((1000, 660), (1032, 1376), (900, 900), (834, 1194), (744, 1133),
                              (852, 393), (700, 900), (699, 850), (393, 852), (360, 420)):
            backgrounds = {}
            for theme in ("light", "dark"):
                with self.subTest(width=width, theme=theme):
                    self.open(width, height, theme, slashless=True)
                    for tag in ("ui-window", "ui-navigation-bar", "ui-button", "ui-search-text-field"):
                        if tag != "ui-search-text-field" or width < 700:
                            expect(self.page.locator(tag).first).to_be_attached()
                        self.assertTrue(self.page.evaluate("tag => !!customElements.get(tag)", tag))
                    if width >= 700:
                        expect(self.search).to_be_hidden()
                        expect(self.page.get_by_test_id("bookmark")).to_have_count(0)
                        self.list_menu("Find a note")
                        expect(self.search).to_be_focused()
                    search = self.search.bounding_box()
                    summary = self.notes.locator(".ui-list-header-summary").bounding_box()
                    field = self.notes.locator("ui-search-text-field").bounding_box()
                    self.assertLessEqual(search["y"] + search["height"], field["y"] + field["height"] + 1)
                    self.assertLess(field["y"] + field["height"], summary["y"])
                    bar = self.notes.locator("ui-navigation-bar").bounding_box()
                    title = self.notes.get_by_role("heading", name="All Notes", exact=True).bounding_box()
                    menu = self.page.get_by_test_id("new-note").bounding_box()
                    expect(self.page.get_by_test_id("list-actions")).to_have_count(0 if width >= 900 else 1)
                    self.assertLessEqual(title["x"] + title["width"], menu["x"] + 1)
                    self.assertAlmostEqual(title["y"] + title["height"] / 2, bar["y"] + bar["height"] / 2, delta=2)
                    row = self.row("Launch plan")
                    row.tap()
                    expect(self.heading("Launch plan")).to_be_visible()
                    mode = self.detail.get_by_test_id("note-mode").bounding_box()
                    self.assertLess(mode["y"], self.heading("Launch plan").bounding_box()["y"])
                    backgrounds[theme] = self.page.locator("ui-window").evaluate(
                        "window => getComputedStyle(window).backgroundColor")
                    sidebar = self.page.get_by_test_id("sidebar-toggle" if width >= 700 else "sidebar-toggle-compact")
                    if width >= 900:
                        expect(self.library).to_be_visible()
                        self.assertLess(self.library.bounding_box()["x"], self.notes.bounding_box()["x"])
                        # The card's dividers at 205 and 471 of 1032, scaled with the window.
                        self.assertAlmostEqual(self.notes.bounding_box()["x"], width * 205 / 1032, delta=1)
                        self.assertAlmostEqual(self.detail.bounding_box()["x"], width * 471 / 1032, delta=1)
                    if width >= 700:
                        expect(row).to_be_visible()
                        self.assertLess(self.notes.bounding_box()["x"], self.detail.bounding_box()["x"])
                        if width < 900:
                            expect(sidebar).to_be_visible()
                            sidebar.tap()
                            expect(self.library).to_be_visible()
                            self.assertAlmostEqual(self.library.bounding_box()["width"], 280, delta=1)
                            expect(self.notes).to_have_attribute("inert", "")
                            self.page.keyboard.press("Escape")
                            expect(sidebar).to_be_focused()
                    else:
                        expect(row).to_have_count(0)
                        self.page.get_by_test_id("note-back").tap()
                        expect(row).to_be_visible()
                        sidebar.tap()
                        expect(self.library).to_be_visible()
                    self.assert_no_overflow()
            if len(backgrounds) == 2:
                self.assertNotEqual(backgrounds["light"], backgrounds["dark"])

    def test_back_button_content_aligns_with_the_toolbar(self):
        for width in (360, 414, 620, 834):
            with self.subTest(width=width):
                self.open(width, 660, "dark")
                if width < 700:
                    self.assert_centered_back_button("sidebar-toggle-compact", "list-actions")
                    self.row("Launch plan").tap()
                    self.assert_centered_back_button("note-back", "note-actions")
                else:
                    self.page.get_by_test_id("sidebar-toggle").tap()
                    self.assert_centered_back_button("library-back")

    def assert_centered_back_button(self, back, action=None):
        button = self.page.get_by_test_id(back)
        bar = button.locator("..").bounding_box()
        self.assertGreaterEqual(button.bounding_box()["height"], 44)
        for content in (button.locator('[part="content"]'), button.locator('[part="content"] ui-image-view')):
            bounds = content.bounding_box()
            self.assertAlmostEqual(bounds["y"] + bounds["height"] / 2, bar["y"] + bar["height"] / 2, delta=1)
        if action:
            bounds = self.page.get_by_test_id(action).locator('[part="content"]').bounding_box()
            self.assertAlmostEqual(bounds["y"] + bounds["height"] / 2, bar["y"] + bar["height"] / 2, delta=1)

    def test_compact_root_graph_and_resize_preserve_navigation(self):
        self.open(393, 852, ready=False)
        expect(self.library).to_be_visible()
        expect(self.notes).to_be_hidden()
        expect(self.detail).to_be_hidden()
        expect(self.page.get_by_test_id("library-back")).to_be_hidden()
        self.control("Graph", self.library).tap()
        expect(self.detail.get_by_role("heading", name="Graph", level=2)).to_be_visible()
        self.page.get_by_role("button", name="Notebooks", exact=True).press("Enter")
        expect(self.library.get_by_role("heading", name="Notebooks")).to_be_focused()
        self.control("All Notes", self.library).tap()
        self.row("Launch plan").tap()
        expect(self.heading("Launch plan")).to_be_visible()
        self.page.set_viewport_size({"width": 852, "height": 393})
        expect(self.notes).to_be_visible()
        expect(self.row("Launch plan")).to_have_attribute("aria-current", "true")
        expect(self.heading("Launch plan")).to_be_visible()
        self.page.set_viewport_size({"width": 393, "height": 852})
        expect(self.notes).to_be_hidden()
        expect(self.heading("Launch plan")).to_be_visible()
        self.page.get_by_test_id("note-back").tap()
        expect(self.row("Launch plan")).to_have_attribute("aria-current", "false")

    def test_compact_note_link_opens_reader_and_forms_fit(self):
        title = self.page.get_by_test_id("reader-compact-title")
        # The iPhone card's centred title stays centred at 360, between Back and the Bookmark and More capsule.
        for width in (360, 393):
            self.page.set_viewport_size({"width": width, "height": 852})
            self.page.goto(self.url + "/?note=1")
            expect(self.heading("Launch plan")).to_be_visible()
            expect(self.library).to_be_hidden()
            expect(title).to_have_text("Notebooks")
            self.page.evaluate("document.fonts.ready")
            bounds = title.bounding_box()
            self.assertAlmostEqual(bounds["x"] + bounds["width"] / 2, width / 2, delta=1)
        expect(self.page.get_by_test_id("bookmark")).to_have_accessible_name("Remove Bookmark")
        self.assertEqual(self.page.get_by_test_id("note-back").get_attribute("title"), None)
        self.page.get_by_test_id("note-actions").tap()
        self.page.get_by_role("button", name="Rename", exact=True).tap()
        sheet = self.page.get_by_test_id("dialog")
        expect(sheet).to_be_visible()
        bounds = sheet.bounding_box()
        self.assertAlmostEqual(bounds["y"], 24, delta=1)
        self.assertGreaterEqual(bounds["x"], 16)
        self.assertLessEqual(bounds["x"] + bounds["width"], 393 - 16)
        self.page.keyboard.press("Escape")
        expect(sheet).to_be_hidden()
        expect(self.heading("Launch plan")).to_be_visible()

    def test_compact_keyboard_and_go_to_note(self):
        self.open(360, 420)
        self.row("Launch plan").press("Enter")
        expect(self.heading("Launch plan")).to_be_visible()
        expect(self.heading("Launch plan")).to_be_focused()
        self.page.get_by_test_id("note-back").press("Enter")
        expect(self.notes.get_by_role("heading", name="All Notes", exact=True)).to_be_focused()
        expect(self.row("Launch plan")).to_be_visible()
        self.page.keyboard.press("Control+o")
        query = self.page.get_by_role("textbox", name="Find or make a note")
        expect(query).to_be_focused()
        query.fill("milest")
        query.press("Enter")
        expect(self.heading("Milestones")).to_be_visible()
        self.page.get_by_test_id("note-back").press("Enter")
        expect(self.row("Milestones")).to_be_visible()
        self.page.get_by_test_id("new-note").press("Space")
        expect(self.heading("Untitled")).to_be_visible()
        self.detail.get_by_role("tab", name="Read").press("Enter")
        expect(self.draft).to_have_count(0)
        self.detail.get_by_role("tab", name="Write").press("Space")
        expect(self.draft).to_be_focused()

    def test_markdown_links_backlinks_tags_search_and_graph(self):
        self.open()
        self.row("Launch plan").tap()
        expect(self.heading("Launch plan")).to_have_count(1)
        expect(self.detail.get_by_text("<script>window.fixtureHtmlRan = true</script>", exact=True)).to_be_visible()
        self.assertIsNone(self.page.evaluate("window.fixtureHtmlRan"))
        expect(self.detail.get_by_text("[[Literal]] #literal", exact=True)).to_be_visible()
        expect(self.control("Literal", self.detail)).to_have_count(0)
        related = self.detail.get_by_test_id("related-notes")
        expect(self.control("Milestones", related)).to_be_visible()
        self.control("Milestones", related).tap()
        expect(self.heading("Milestones")).to_be_visible()
        self.row("Launch plan").tap()
        self.control("the timeline", self.detail).tap()
        expect(self.heading("Milestones")).to_be_visible()
        backlinks = self.detail.get_by_role("heading", name="Linked from").locator("..")
        # As on the card, previews and excerpts leave tags to the meta line; a preview is the first sentence.
        expect(backlinks.get_by_text("Review the timeline and New idea.", exact=True)).to_be_visible()
        expect(self.row("Milestones").locator(".ui-list-subtitle")).to_have_text("Confirm the shipment date.")
        backlinks.get_by_role("link", name=re.compile("^Launch plan")).tap()
        expect(self.heading("Launch plan")).to_be_visible()
        self.control("work", self.library).tap()
        expect(self.row("Milestones")).to_be_visible()
        expect(self.row(LONG_TITLE)).to_have_count(0)
        self.control("All Notes", self.library).tap()
        self.reveal_search()
        self.search.fill("SHIPMENT")
        expect(self.row("Milestones")).to_be_visible()
        expect(self.row("Launch plan")).to_have_count(0)
        self.search.fill("")
        self.control("Graph", self.library).tap()
        expect(self.detail.get_by_text("3 notes · 1 link", exact=True)).to_be_visible()
        graph = self.page.get_by_test_id("graph")
        expect(graph.get_by_role("button", name=re.compile("^Open "))).to_have_count(3)
        expect(graph.locator("svg line")).to_have_count(1)
        self.control("Open Milestones", graph).tap()
        expect(self.heading("Milestones")).to_be_visible()
        self.row("Launch plan").tap()
        self.control("New idea", self.detail.locator("article")).tap()
        expect(self.heading("New idea")).to_be_visible()
        expect(self.draft).to_have_value("")

    def test_render_highlight_and_completed_task_label(self):
        # A done task reads plain, as on the card (decision of 12 December: a function the card does not draw).
        self.workspace.notes[1]["body"] = (
            "Keep the scope small. ==No **new** features after freeze.== `==unchanged==`\n\n"
            "- [x] Draft the announcement\n  - [ ] Check the date\n"
        )
        self.open(393, 852)
        self.row("Launch plan").tap()
        article = self.detail.locator("article")
        expect(article.locator("mark")).to_have_text("No new features after freeze.")
        expect(article.locator("mark strong")).to_have_text("new")
        expect(article.locator("code")).to_have_text("==unchanged==")
        decoration = article.get_by_text("Draft the announcement", exact=True).evaluate(
            "label => getComputedStyle(label).textDecorationLine")
        nested = article.get_by_text("Check the date", exact=True).evaluate(
            "label => getComputedStyle(label).textDecorationLine")
        self.assertEqual(decoration, "none")
        self.assertEqual(nested, "none")

    def test_search_empty_matches_prototype_placement(self):
        self.open(1000, 660)
        self.reveal_search()
        self.search.fill("zzz")
        self.notes.get_by_role("heading", name="Search", exact=True).wait_for()
        expect(self.notes.get_by_text("No note in “Field Notes” has “zzz” in it.")).to_be_visible()
        expect(self.detail.get_by_role("heading", name="No Note Open")).to_be_visible()
        for pane in (self.notes, self.detail):
            region = pane.locator(".ui-workspace-scroll").bounding_box()
            state = pane.locator("ui-content-unavailable-view").bounding_box()
            self.assertAlmostEqual(state["y"] + state["height"] / 2, region["y"] + region["height"] / 2, delta=5)
            expect(pane.locator("ui-content-unavailable-view ui-image-view")).to_be_visible()
        self.search.fill("")
        expect(self.notes.get_by_role("heading", name="All Notes", exact=True)).to_be_visible()
        expect(self.row("Launch plan")).to_be_visible()

    def test_inline_tag_filters_notes_without_changing_code_or_links(self):
        self.workspace.notes[1]["body"] = (
            "Plan the event with #Launch. See [[Milestones|the #timeline]] "
            "and [the #guide](https://example.com/docs#fragment).\n\n"
            "`literal #inline`\n\n```text\nliteral #fenced\n```"
        )
        self.workspace.notes[2]["body"] = "Set the date for #launch."
        self.open(360, 420)
        self.row("Launch plan").tap()
        prose = self.detail.locator("article")
        expect(prose.locator("p code")).to_have_text("literal #inline")
        expect(prose.locator("pre code")).to_have_text("literal #fenced")
        expect(self.control("the #timeline", prose)).to_be_visible()
        expect(self.control("the #guide", prose)).to_have_attribute(
            "href", "https://example.com/docs#fragment")
        expect(prose.get_by_role("link")).to_have_count(3)
        self.control("#Launch", prose).tap()
        expect(self.notes.get_by_role("heading", name="#launch", exact=True)).to_be_visible()
        expect(self.row("Launch plan")).to_be_visible()
        expect(self.row("Milestones")).to_be_visible()
        expect(self.row(LONG_TITLE)).to_have_count(0)

    def test_write_autosaves_and_survives_reload(self):
        self.open(360, 420)
        self.page.get_by_test_id("new-note").click()
        expect(self.heading("Untitled")).to_be_visible()
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.ok
                                      and r.request.post_data_json["body"] == "**Keep this** #work"):
            self.draft.fill("**Keep this** #work")
        self.page.reload()
        self.control("All Notes", self.library).tap()
        self.row("Untitled").tap()
        expect(self.detail.get_by_text("Keep this", exact=True)).to_be_visible()

    def test_failed_save_keeps_draft_and_blocks_navigation(self):
        self.open()
        self.row("Launch plan").tap()
        self.detail.get_by_role("tab", name="Write").tap()
        self.workspace.refuse_saves = True
        self.draft.fill("Draft kept while unavailable")
        expect(self.detail.get_by_text("Couldn’t save", exact=True)).to_be_visible()
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.status == 503):
            self.row("Milestones").tap()
        expect(self.heading("Launch plan")).to_be_visible()
        expect(self.draft).to_have_value("Draft kept while unavailable")
        self.workspace.refuse_saves = False
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.ok):
            self.draft.fill("Draft kept after recovery")
        self.page.reload()
        self.row("Launch plan").tap()
        expect(self.detail.get_by_text("Draft kept after recovery", exact=True)).to_be_visible()

    def test_task_and_bookmark_persist(self):
        self.open()
        self.row("Launch plan").tap()
        task = self.detail.get_by_role("checkbox")
        expect(task).not_to_be_checked()
        expect(task).to_have_accessible_name("Not done: Check venue")
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.ok):
            task.press("Space")
        self.page.reload()
        self.row("Launch plan").tap()
        expect(task).to_be_checked()
        expect(task).to_have_accessible_name("Done: Check venue")
        self.row("Milestones").tap()
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.ok
                                       and r.url.endswith("/bookmark")):
            self.toggle_bookmark()
        self.control("Bookmarked", self.library).tap()
        expect(self.row("Milestones")).to_be_visible()
        expect(self.row(LONG_TITLE)).to_have_count(0)
        self.page.get_by_test_id("note-actions").tap()
        expect(self.control("Remove Bookmark", self.page.get_by_test_id("dialog"))).to_be_visible()
        self.page.keyboard.press("Escape")

    def test_today_opens_one_note_for_the_local_date(self):
        self.open()
        self.open_today()
        expect(self.heading("2026-12-03")).to_be_visible()
        expect(self.draft).to_have_value("")
        self.draft.fill("Daily capture")
        self.open_today()
        expect(self.detail.get_by_text("Daily capture", exact=True)).to_be_visible()
        expect(self.row("2026-12-03")).to_have_count(1)

    def test_external_edit_can_be_resolved_without_losing_my_draft(self):
        self.open()
        self.row("Launch plan").tap()
        self.detail.get_by_role("tab", name="Write").tap()
        self.workspace.notes[1].update(body="Edited by an agent", revision=2)
        self.draft.fill("My local text")
        expect(self.control("Keep Mine", self.detail)).to_be_visible()
        expect(self.draft).to_have_value("My local text")
        self.row("Milestones").tap()
        expect(self.heading("Launch plan")).to_be_visible()
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.ok):
            self.control("Keep Mine", self.detail).tap()
        self.page.reload()
        self.row("Launch plan").tap()
        expect(self.detail.get_by_text("My local text", exact=True)).to_be_visible()

    def test_notebook_switch_and_rename_and_delete(self):
        self.open()
        self.page.get_by_test_id("notebook-actions").tap()
        dialog = self.page.get_by_test_id("dialog")
        dialog.get_by_role("button", name="Personal", exact=True).tap()
        expect(self.row("Weekend plans")).to_be_visible()
        expect(self.row("Launch plan")).to_have_count(0)
        self.page.get_by_test_id("notebook-actions").tap()
        dialog.get_by_role("button", name=re.compile("Field Notes")).tap()
        self.row("Milestones").tap()
        self.page.get_by_test_id("note-actions").tap()
        dialog.get_by_role("button", name="Rename", exact=True).tap()
        dialog.get_by_role("textbox").fill("Delivery dates")
        with self.page.expect_response(lambda r: r.request.method == "PATCH" and r.ok
                                       and r.url.endswith("/title")):
            dialog.get_by_role("textbox").press("Enter")
        expect(self.heading("Delivery dates")).to_be_visible()
        self.row("Launch plan").tap()
        self.control("the timeline", self.detail).tap()
        expect(self.heading("Delivery dates")).to_be_visible()
        self.page.get_by_test_id("note-actions").tap()
        dialog.get_by_role("button", name=re.compile("^Delete")).tap()
        with self.page.expect_response(lambda r: r.request.method == "DELETE" and r.status == 204):
            dialog.get_by_role("button", name="Delete", exact=True).tap()
        expect(self.row("Delivery dates")).to_have_count(0)
        self.row("Launch plan").tap()
        self.control("the timeline", self.detail).tap()
        expect(self.heading("Delivery dates")).to_be_visible()
        expect(self.draft).to_have_value("")

    def test_new_notebook_can_be_deleted_after_confirmation(self):
        self.open()
        actions = self.page.get_by_test_id("notebook-actions")
        dialog = self.page.get_by_test_id("dialog")
        actions.tap()
        dialog.get_by_role("button", name="New Notebook", exact=True).tap()
        name = dialog.get_by_role("textbox", name="Notebook name")
        expect(name).to_be_focused()
        name.fill("Research")
        name.press("Enter")
        expect(self.control("Research", self.library)).to_be_visible()
        expect(self.row("Launch plan")).to_have_count(0)
        actions.tap()
        dialog.get_by_role("button", name="Delete Notebook", exact=True).tap()
        dialog.get_by_role("button", name="Cancel", exact=True).tap()
        expect(self.control("Research", self.library)).to_be_visible()
        actions.tap()
        dialog.get_by_role("button", name="Delete Notebook", exact=True).tap()
        dialog.get_by_role("button", name="Delete", exact=True).tap()
        expect(self.row("Launch plan")).to_be_visible()

    def test_long_content_and_zoom_at_minimum_width(self):
        self.open(360, 420)
        self.row(LONG_TITLE).tap()
        expect(self.heading(LONG_TITLE)).to_be_visible()
        self.assert_no_overflow()
        code = self.detail.locator("pre")
        expect(code).to_be_visible()
        self.assertTrue(code.evaluate("el => el.scrollWidth > el.clientWidth"))
        self.detail.get_by_role("tab", name="Write").tap()
        expect(self.draft).to_have_value(LONG_NOTE)
        self.assert_no_overflow()
        self.assertTrue(self.draft.evaluate("el => el.scrollWidth <= el.clientWidth + 1"))
        viewport = self.page.locator('meta[name="viewport"]').get_attribute("content") or ""
        self.assertNotRegex(viewport, r"user-scalable\s*=\s*no|maximum-scale\s*=\s*1\b")

    def test_load_failure_has_one_retry(self):
        self.workspace.refuse_load = True
        self.open(360, 420, ready=False)
        retry = self.control("Try Again")
        expect(retry).to_have_count(1)
        self.workspace.refuse_load = False
        retry.tap()
        expect(self.library.get_by_test_id("notebook-actions")).to_be_visible()
        expect(self.library).to_be_visible()
        self.control("All Notes", self.library).tap()
        expect(self.row("Launch plan")).to_be_visible()
        expect(retry).to_have_count(0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=("chromium", "webkit"), default="chromium")
    parser.add_argument("--browser-executable", type=Path)
    parser.add_argument("--public-dir", type=Path, default=Path(__file__).resolve().parents[2] / "app/public")
    parser.add_argument("tests", nargs="*", help="Optional unittest test names")
    options = parser.parse_args()
    with sync_playwright() as playwright:
        browser = getattr(playwright, options.browser).launch(executable_path=options.browser_executable)
        unittest.main(argv=[__file__, "-v", *options.tests])
