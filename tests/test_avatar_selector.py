"""Avatar matching against the real config/avatars.json. Brand briefs are dummy data."""
import pytest

from pipeline.avatar_selector import audience_gender, load_avatar_library, select_avatar, tag_matches


def brief(category="e-commerce", audience="", pitch="", benefits=None):
    return {"category": category, "target_audience": audience, "one_line_pitch": pitch,
            "key_benefits": benefits or [], "tone_of_voice": "casual", "product_name": "Acme"}


@pytest.mark.parametrize("b, expected", [
    (brief(audience="Indian men aged 18-30 who follow fashion trends",
           pitch="Men's fast-fashion brand offering trendy, affordable clothing"), "streetwear_male_sawyer"),
    (brief(audience="Women aged 18-35 who follow skincare-first beauty trends",
           pitch="Glowy skincare and makeup products"), "beauty_female_gala"),
    (brief(audience="Urban coffee enthusiasts aged 22-38",
           pitch="Specialty coffee roaster delivering freshly roasted beans to your home"), "home_female_liza"),
    (brief(category="SaaS - Enterprise platform", audience="Enterprise CX leaders at large brands",
           pitch="AI-powered platform for customer service teams"), "expert_male_raul"),
    (brief(audience="Gen Z who want stylish audio gear",
           pitch="Affordable earbuds, headphones and smartwatches"), "casual_male_1"),
    (brief(audience="Health-conscious millennials who miss soda",
           pitch="A prebiotic soda that tastes like real soda"), "casual_female_1"),
])
def test_brands_get_a_fitting_avatar(b, expected):
    assert select_avatar(b)["label"] == expected


def test_audience_gender_beats_tags():
    # Fashion tags fit Gala too, but a men's audience must get a man.
    b = brief(audience="Young men who love fashion and makeup-free grooming", pitch="Fashion and apparel")
    assert select_avatar(b)["gender"] == "male"
    b = brief(audience="Young women who love streetwear", pitch="Streetwear and sneakers")
    assert select_avatar(b)["gender"] == "female"


@pytest.mark.parametrize("audience, expected", [
    ("Indian men aged 18-30", "male"),
    ("Women aged 18-35", "female"),
    ("Millennials and Gen Z", None),
    ("Men and women who travel", None),
    ("Females 25-40", "female"),  # 'male' inside 'females' must not count
])
def test_audience_gender(audience, expected):
    assert audience_gender({"target_audience": audience}) == expected


def test_tags_match_whole_words_only():
    assert tag_matches("app", "a budgeting app for students")
    assert tag_matches("sneaker", "limited sneakers drop")
    assert not tag_matches("app", "affordable apparel")
    assert not tag_matches("male", "female founders")


def test_no_signal_falls_back_to_first_avatar():
    empty = {"category": "", "target_audience": "", "one_line_pitch": "", "tone_of_voice": ""}
    assert select_avatar(empty) == load_avatar_library()[0]


def test_every_avatar_has_ids_gender_and_tags():
    for a in load_avatar_library():
        assert a["avatar_id"] and a["voice_id"] and a["tags"]
        assert a["gender"] in ("male", "female")
