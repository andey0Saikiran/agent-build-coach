from coachlib.format_lint import lint

POS = "Step 2 of 6 · Spec · beat 12 of 37"


def msg(*parts):
    return "\n".join(parts)


def test_ok_next_message():
    m = msg(POS, "", "✓ `git log` shows one commit", "", "That fits the spec. The next step is the tools.", "", 'Say "next" when you are ready.')
    assert lint(m, "guided", closing="next") == []


def test_ok_prompt_message_and_prompt_words_not_counted():
    long_prompt = " ".join(["word"] * 300)
    m = msg(POS, "", "Send this to the build pane.", "", "In the BUILD pane, send:", "", "```text", long_prompt, "```", "", 'Type "done" when Claude has stopped.')
    assert lint(m, "guided", kind="prompt", closing="done") == []


def test_missing_position_line():
    m = msg("Here is the thing.", "", 'Say "next" when you are ready.')
    out = lint(m, "guided")
    assert any(v.startswith("position line") for v in out)


def test_position_line_beat_letter_and_step0():
    m = msg("Step 0 of 6 · Set the stage · beat 3b of 37", "", "Text.", "", 'Say "next" when you are ready.')
    assert lint(m, "guided") == []


def test_start_and_plan_are_allowed_first_lines():
    assert lint(msg("Start", "", "Hello.", "", "Until when can you work today?"), "guided") == []
    assert lint(msg("Plan", "", "Six steps.", "", 'Say "next" when you are ready.'), "guided") == []


def test_paced_needs_time():
    m = msg(POS, "", "Text.", "", 'Say "next" when you are ready.')
    assert any(v.startswith("position line") for v in lint(m, "paced"))
    ok = msg(POS + " · 12 min · gate 1 at 15", "", "Text.", "", 'Say "next" when you are ready.')
    assert lint(ok, "paced") == []
    done = msg("Step 4 of 6 · Prove it · beat 27 of 37 · 52 min · gates done", "", "Text.", "", 'Say "next" when you are ready.')
    assert lint(done, "paced") == []
    wrong_gate = msg(POS + " · 12 min · gate 4 at 15", "", "Text.", "", 'Say "next" when you are ready.')
    assert lint(wrong_gate, "paced")


def test_word_cap_and_extended():
    body = " ".join(["word"] * 140)
    m = msg(POS, "", body + ".", "", 'Say "next" when you are ready.')
    assert any(v.startswith("word cap") for v in lint(m, "guided"))
    # beat 27 is an extended message (170)
    m27 = msg("Step 4 of 6 · Prove it · beat 27 of 37", "", body + ".", "", 'Type "done" when it has stopped, and paste the last lines here.')
    assert lint(m27, "guided", beat_id="27", closing="done_paste") == []
    huge = msg(POS, "", " ".join(["word"] * 200), "", 'Say "next" when you are ready.')
    assert any(v.startswith("word cap") for v in lint(huge, "guided", beat_id="27"))


def test_check_lines_at_most_three():
    lines = ["✓ one", "✓ two", "✗ three", "✓ four"]
    m = msg(POS, "", *lines, "", "Text.", "", 'Say "next" when you are ready.')
    assert any(v.startswith("check lines") for v in lint(m, "guided"))
    m3 = msg(POS, "", *lines[:3], "", "Text.", "", 'Say "next" when you are ready.')
    assert lint(m3, "guided") == []


def test_praise_words():
    m = msg(POS, "", "That is a great spec and well done.", "", 'Say "next" when you are ready.')
    out = [v for v in lint(m, "guided") if v.startswith("praise")]
    assert len(out) == 2
    ok = msg(POS, "", "Goodness of fit is not a word we use. Strongly typed.", "", 'Say "next" when you are ready.')
    assert not [v for v in lint(ok, "guided") if v.startswith("praise")]


def test_closing_line_rules():
    bad = msg(POS, "", "Text.", "", "Let me know how it goes.")
    assert any(v.startswith("closing line") for v in lint(bad, "guided"))
    q = msg(POS, "", "Text.", "", "Who is wrong, the agent or the test?")
    assert lint(q, "guided", closing="question") == []
    assert any(v.startswith("closing line") for v in lint(q, "guided", closing="done"))
    wrong_kind = msg(POS, "", "Text.", "", 'Say "next" when you are ready.')
    assert any(v.startswith("closing line") for v in lint(wrong_kind, "guided", closing="done"))
    beat1 = msg("Step 0 of 6 · Set the stage · beat 1 of 37", "", "Text.", "", 'Come back to this chat and type "done" when Claude has answered.')
    assert lint(beat1, "guided", beat_id="1", closing="done") == []


def test_closing_ignores_code_block_at_end():
    m = msg(POS, "", "In the BUILD pane, send:", "", 'Type "done" when Claude has stopped.', "", "```text", "hello", "```")
    # the closing line must come after the block, so the message ends in prose before the block: still the prose's last line
    assert lint(m, "guided", kind="prompt", closing="done") == []


def test_one_code_block_unless_allowed():
    m = msg(POS, "", "```text", "a", "```", "", "```text", "b", "```", "", 'Say "next" when you are ready.')
    assert any(v.startswith("code blocks") for v in lint(m, "guided"))
    assert lint(m, "guided", max_blocks=2) == []


def test_unclosed_fence():
    m = msg(POS, "", "```text", "a", "", 'Say "next" when you are ready.')
    assert any("unclosed" in v for v in lint(m, "guided"))


def test_drill_hour_interviewer_lines():
    assert lint("Interviewer: The hour starts now.", "drill") == []
    assert lint("Interviewer: Make an assumption, write it in the spec, and tell me.", "drill") == []
    assert any("praise" in v for v in lint("Interviewer: That is a good plan.", "drill"))
    assert any("closing" in v for v in lint(msg("Interviewer: Fine.", 'Say "next" when you are ready.'), "drill"))


def test_drill_setup_and_debrief_first_lines():
    m = msg("Run 2 · debrief", "", "Interviewer: How would you take this to production?")
    assert lint(m, "drill") == []
    setup = msg("Run 2 · setup", "", "Do these.", "", "```text", "a", "```", "", "```text", "b", "```", "", "```text", "c", "```", "", 'Come back to this chat when Claude has stopped. Type "done" and the mode that the row under the message box shows.')
    assert lint(setup, "drill", closing="done") == []


def test_empty_and_bad_mode():
    assert lint("", "guided") == ["empty message"]
    import pytest

    with pytest.raises(ValueError):
        lint("x", "nope")


def test_beat1_two_blocks_and_extended_cap_via_runtime_metadata():
    from coachlib.web.coach_runtime import lint_reply

    prose = " ".join(["word"] * 150)
    m = msg("Step 0 of 6 · Set the stage · beat 1 of 37", "", prose, "", "```text", "~/coach-builds/x", "```", "", "```text", "Which folder?", "```",
            "", 'Come back to this chat and type "done" when Claude has answered.')
    assert lint_reply(m, "guided", "1") == []
    # unknown beat falls back to the strict defaults (one block, 120 words)
    assert lint_reply(m, "guided", None)
    # a different beat with the same text is still strict
    assert any("code blocks" in v for v in lint_reply(m, "guided", "4"))
