"""
Test - common utility functions
"""

from datetime import date, timedelta
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.db.models.query import QuerySet
from django.http import Http404, HttpRequest
from django.urls import reverse

from ...common.form_extract_utils import FieldLabelAndValue
from ...common.sitemap import PlatformPage
from ...simplified.models import SimplifiedCase
from ..forms import WcagCheckResultInitialFormset
from ..models import (
    AuditOverview,
    StatementAudit,
    StatementCheck,
    StatementCheckResult,
    WcagAudit,
    WcagCheckResultInitial,
    WcagCheckResultInitialNotesHistory,
    WcagCheckResultRetest,
    WcagCheckResultRetestNotesHistory,
    WcagDefinition,
    WcagPageInitial,
    WcagPageRetest,
)
from ..utils import (
    add_to_wcag_check_result_initial_notes_history,
    add_to_wcag_check_result_restest_notes_history,
    create_mandatory_pages_for_new_audit,
    create_or_update_wcag_check_result_initials_for_page,
    create_retest_wcag_audit_and_check_results,
    create_statement_audit_and_check_results,
    create_statement_checks_for_new_audit,
    create_wcag_check_result_retests_for_wcag_audit,
    get_audit_summary_context,
    get_next_platform_page_equality_body,
    get_next_platform_page_twelve_week,
    get_next_platform_page_wcag_page_initial,
    get_other_pages_with_retest_notes,
    get_wcag_page_initial_wcag_check_result_initials_formset,
    index_or_404,
    other_wcag_page_initial_failed_wcag_check_result_initials,
    update_published_report_data_updated_time,
)
from .create_test_data import (
    WCAG_TYPE_AXE_NAME,
    WCAG_TYPE_MANUAL_NAME,
    create_initial_statement_audit,
    create_initial_wcag_audit,
    create_retest_statement_audit,
    create_retest_wcag_audit,
    create_simplified_case_and_full_test_results,
)

TODAY: date = date.today()
HOME_PAGE_URL: str = "https://example.com/home"
USER_FIRST_NAME = "John"
USER_LAST_NAME = "Smith"
TYPES_OF_OF_PAGES_CREATED_WITH_NEW_AUDIT: list[str] = [
    WcagPageInitial.Type.HOME,
    WcagPageInitial.Type.CONTACT,
    WcagPageInitial.Type.STATEMENT,
    WcagPageInitial.Type.PDF,
    WcagPageInitial.Type.FORM,
]
NUMBER_OF_PAGES_CREATED_WITH_NEW_AUDIT: int = len(
    TYPES_OF_OF_PAGES_CREATED_WITH_NEW_AUDIT
)
NUMBER_OF_WCAG_PER_TYPE_OF_PAGE: int = 1
NUMBER_OF_HTML_PAGES: int = 4
UPDATED_NOTE: str = "Updated note"
NEW_CHECK_NOTE: str = "New note"
OLD_CHECK_RESULT_NOTES: str = "Old check result notes"
NEW_CHECK_RESULT_NOTES: str = "New check result notes"
OLD_RETEST_NOTES: str = "Old retest notes"
NEW_RETEST_NOTES: str = "New retest notes"
EXPECTED_AUDIT_REPORT_OPTIONS_ROWS: list[FieldLabelAndValue] = [
    FieldLabelAndValue(
        value="An accessibility statement for the website was not found.",
        label="Accessibility statement",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it was not in the correct format",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it was not specific enough",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="accessibility issues were found during the test that were not included in the statement",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="mandatory wording is missing",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="we require more information covering the disproportionate burden claim",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it required more information detailing the accessibility issues",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it includes a deadline of XXX for fixing XXX issues and this has not been completed",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it includes a deadline of XXX for fixing XXX issues and this is not sufficient",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it is out of date and needs to be reviewed",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it must link directly to the Equality Advisory and Support Service (EASS) website",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="it is a requirement that accessibility statements are accessible. Some users may experience"
        " difficulties using PDF documents. It may be beneficial for users if there was a HTML version of your"
        " full accessibility statement.",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="in 2020 the GOV.UK sample template was updated to include an extra mandatory piece of information"
        " to outline the scope of your accessibility statement. This needs to be added to your statement.",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="your statement should be prominently placed on the homepage of the website or made available"
        " on every web page, for example in a static header or footer, as per the legislative requirement.",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="",
        label="Extra wording for report",
        type="notes",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="Errors were found",
        label="What to do next",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="They have an acceptable statement but need to change it because of the errors we found",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="They don’t have a statement, or it is in the wrong format",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="They have a statement but it is not quite right",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="Their statement matches",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="No",
        label="Disproportionate burden",
        type="text",
        extra_label="",
        external_url=True,
    ),
    FieldLabelAndValue(
        value="",
        label="Notes",
        type="notes",
        extra_label="",
        external_url=True,
    ),
]


def test_index_or_404():
    items: str = ["a", "b", "c"]

    assert index_or_404(items=items, item="b") == 1

    with pytest.raises(Http404):
        index_or_404(items=items, item="d")


@pytest.mark.django_db
def test_create_or_update_wcag_check_result_initials_for_page():
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    wcag_page_initial: WcagPageInitial = WcagPageInitial.objects.get(
        wcag_audit=wcag_audit, page_type=WcagPageInitial.Type.HOME
    )

    wcag_check_result_initials: QuerySet[WcagCheckResultInitial] = (
        WcagCheckResultInitial.objects.filter(wcag_page_initial=wcag_page_initial)
    )

    number_of_forms: int = len(wcag_check_result_initials) + 1
    formset_data: dict[str, int | str] = {
        "form-TOTAL_FORMS": number_of_forms,
        "form-INITIAL_FORMS": number_of_forms,
        "form-MIN_NUM_FORMS": 0,
        "form-MAX_NUM_FORMS": 1000,
    }
    for count, wcag_check_result_initial in enumerate(wcag_check_result_initials):
        formset_data[f"form-{count}-wcag_definition"] = (
            wcag_check_result_initial.wcag_definition.id
        )
        formset_data[f"form-{count}-check_result_state"] = (
            WcagCheckResultInitial.Result.ERROR
        )
        formset_data[f"form-{count}-notes"] = UPDATED_NOTE

    new_form_index: int = len(wcag_check_result_initials)
    new_wcag_definition: WcagDefinition = WcagDefinition.objects.get(
        type=WcagDefinition.Type.AXE, name=WCAG_TYPE_AXE_NAME
    )
    formset_data[f"form-{new_form_index}-wcag_definition"] = new_wcag_definition.id
    formset_data[f"form-{new_form_index}-check_result_state"] = (
        WcagCheckResultInitial.Result.ERROR
    )
    formset_data[f"form-{new_form_index}-notes"] = NEW_CHECK_NOTE

    check_results_formset: WcagCheckResultInitialFormset = (
        WcagCheckResultInitialFormset(formset_data)
    )
    check_results_formset.is_valid()

    assert (
        wcag_audit.simplified_case.audit_overview.published_report_data_updated_time
        is None
    )

    create_or_update_wcag_check_result_initials_for_page(
        user=wcag_audit.simplified_case.auditor,
        wcag_page_initial=wcag_page_initial,
        check_result_forms=check_results_formset.forms,
    )

    updated_check_result: WcagCheckResultInitial = WcagCheckResultInitial.objects.get(
        wcag_page_initial=wcag_page_initial, type=WcagDefinition.Type.MANUAL
    )

    assert (
        updated_check_result.check_result_state == WcagCheckResultInitial.Result.ERROR
    )
    assert updated_check_result.notes == UPDATED_NOTE

    updated_wcag_audit: WcagAudit = WcagAudit.objects.get(id=wcag_audit.id)

    assert (
        updated_wcag_audit.simplified_case.audit_overview.published_report_data_updated_time
        is not None
    )


@pytest.mark.django_db
def test_get_all_possible_check_results_for_page():
    """Test building list of all possible test results"""
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    wcag_page_initial: WcagPageInitial = WcagPageInitial.objects.get(
        wcag_audit=wcag_audit, page_type=WcagPageInitial.Type.HOME
    )
    WcagDefinition.objects.create(type=WcagDefinition.Type.AXE, name=WCAG_TYPE_AXE_NAME)
    wcag_definitions: list[WcagDefinition] = list(WcagDefinition.objects.all())

    all_check_results: list[
        dict[str, str | WcagDefinition | WcagCheckResultInitial]
    ] = get_wcag_page_initial_wcag_check_result_initials_formset(
        wcag_page_initial=wcag_page_initial, wcag_definitions=wcag_definitions
    )

    assert len(all_check_results) == 80

    pdf_wcag_definitions: list[WcagDefinition] = list(
        WcagDefinition.objects.filter(type=WcagDefinition.Type.PDF)
    )

    assert len(pdf_wcag_definitions) > 3
    assert all_check_results[:3] == [
        {
            "wcag_definition": pdf_wcag_definitions[0],
            "wcag_check_result_initial": None,
            "check_result_state": WcagCheckResultInitial.Result.NOT_TESTED,
            "notes": "",
            "issue_identifier": "",
        },
        {
            "wcag_definition": pdf_wcag_definitions[1],
            "wcag_check_result_initial": None,
            "check_result_state": WcagCheckResultInitial.Result.NOT_TESTED,
            "notes": "",
            "issue_identifier": "",
        },
        {
            "wcag_definition": pdf_wcag_definitions[2],
            "wcag_check_result_initial": None,
            "check_result_state": WcagCheckResultInitial.Result.NOT_TESTED,
            "notes": "",
            "issue_identifier": "",
        },
    ]


@pytest.mark.django_db
def test_create_mandatory_pages_for_new_audit():
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create(
        home_page_url=HOME_PAGE_URL
    )
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    create_mandatory_pages_for_new_audit(wcag_audit=wcag_audit)

    assert wcag_audit.wcagpageinitial_set.all().count() == len(
        WcagPageInitial.MANDATORY_PAGE_TYPES
    )

    home_page: WcagPageInitial = wcag_audit.wcagpageinitial_set.get(
        page_type=WcagPageInitial.Type.HOME
    )

    assert home_page.url == HOME_PAGE_URL


@pytest.mark.django_db
def test_create_statement_checks_for_new_audit():
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    statement_audit: StatementAudit = StatementAudit.objects.create(
        simplified_case=simplified_case
    )

    assert (
        StatementCheckResult.objects.filter(statement_audit=statement_audit).count()
        == 0
    )

    create_statement_checks_for_new_audit(statement_audit=statement_audit)

    number_of_statement_checks: int = StatementCheck.objects.on_date(TODAY).count()

    assert (
        StatementCheckResult.objects.filter(statement_audit=statement_audit).count()
        == number_of_statement_checks
    )


@pytest.mark.django_db
def test_create_skips_future_statement_checks():
    """
    Test creation of statement check results for audit skips future
    statement checks.
    """
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    statement_audit: StatementAudit = StatementAudit.objects.create(
        simplified_case=simplified_case
    )
    future_statement_check: StatementCheck = StatementCheck.objects.all().first()
    future_statement_check.date_start = date.today() + timedelta(days=10)
    future_statement_check.save()

    create_statement_checks_for_new_audit(statement_audit=statement_audit)

    number_of_statement_checks: int = StatementCheck.objects.on_date(TODAY).count()

    assert (
        StatementCheckResult.objects.filter(statement_audit=statement_audit).count()
        == number_of_statement_checks
    )


@pytest.mark.django_db
def test_create_skips_past_statement_checks():
    """
    Test creation of statement check results for audit skips past
    statement checks.
    """
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    statement_audit: StatementAudit = StatementAudit.objects.create(
        simplified_case=simplified_case
    )
    past_statement_check: StatementCheck = StatementCheck.objects.all().first()
    past_statement_check.date_end = date.today() - timedelta(days=10)
    past_statement_check.save()

    create_statement_checks_for_new_audit(statement_audit=statement_audit)

    number_of_statement_checks: int = StatementCheck.objects.on_date(TODAY).count()

    assert (
        StatementCheckResult.objects.filter(statement_audit=statement_audit).count()
        == number_of_statement_checks
    )


@pytest.mark.django_db
def test_create_retest_wcag_audit_and_check_results_twelve_week():
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    audit_overview: AuditOverview = initial_wcag_audit.simplified_case.audit_overview
    for wcag_check_result_initial in WcagCheckResultInitial.objects.filter(
        wcag_audit=initial_wcag_audit
    ):
        wcag_check_result_initial.check_result_state = (
            WcagCheckResultInitial.Result.ERROR
        )
        wcag_check_result_initial.save()

    new_wcag_audit: WcagAudit = create_retest_wcag_audit_and_check_results(
        audit_overview=audit_overview,
        audit_round_type=WcagAudit.AuditRoundType.TWELVE_WEEK,
    )

    assert new_wcag_audit.round_number == 1
    assert new_wcag_audit.equality_body_previous_retest_wcag_audit is None
    assert new_wcag_audit.wcag_page_retests.count() == 6
    assert new_wcag_audit.wcag_check_result_retests.count() == 11


@pytest.mark.django_db
def test_create_retest_wcag_audit_and_check_results_equality_body():
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    audit_overview: AuditOverview = initial_wcag_audit.simplified_case.audit_overview
    for wcag_check_result_initial in WcagCheckResultInitial.objects.filter(
        wcag_audit=initial_wcag_audit
    ):
        wcag_check_result_initial.check_result_state = (
            WcagCheckResultInitial.Result.ERROR
        )
        wcag_check_result_initial.save()
    twelve_week_wcag_audit = create_retest_wcag_audit(
        initial_wcag_audit=initial_wcag_audit
    )

    new_wcag_audit: WcagAudit = create_retest_wcag_audit_and_check_results(
        audit_overview=audit_overview,
        audit_round_type=WcagAudit.AuditRoundType.EQUALITY_BODY,
    )

    assert new_wcag_audit.round_number == 2
    assert (
        new_wcag_audit.equality_body_previous_retest_wcag_audit
        == twelve_week_wcag_audit
    )
    assert new_wcag_audit.wcag_page_retests.count() == 6
    assert new_wcag_audit.wcag_check_result_retests.count() == 11


@pytest.mark.django_db
def test_create_statement_audit_and_check_results():
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    audit_overview: AuditOverview = AuditOverview.objects.create(
        simplified_case=simplified_case
    )

    initial_statement_audit: StatementAudit = create_statement_audit_and_check_results(
        audit_overview=audit_overview,
    )

    assert initial_statement_audit.round_number == 0
    assert initial_statement_audit.statement_check_results.count() > 0

    twelve_week_statement_audit: StatementAudit = (
        create_statement_audit_and_check_results(
            audit_overview=audit_overview,
            audit_round_type=StatementAudit.AuditRoundType.TWELVE_WEEK,
        )
    )

    assert twelve_week_statement_audit.round_number == 1
    assert (
        twelve_week_statement_audit.statement_check_results.count()
        == initial_statement_audit.statement_check_results.count()
    )

    equality_body_statement_audit: StatementAudit = (
        create_statement_audit_and_check_results(
            audit_overview=audit_overview,
            audit_round_type=StatementAudit.AuditRoundType.EQUALITY_BODY,
        )
    )

    assert equality_body_statement_audit.round_number == 2
    assert (
        equality_body_statement_audit.statement_check_results.count()
        == initial_statement_audit.statement_check_results.count()
    )


@pytest.mark.django_db
def test_get_next_platform_page_audit_with_no_pages():
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    for wcag_page_initial in WcagPageInitial.objects.filter(wcag_audit=wcag_audit):
        wcag_page_initial.url = ""
        wcag_page_initial.save()

    platform_page: PlatformPage = get_next_platform_page_wcag_page_initial(
        wcag_audit=wcag_audit
    )

    assert platform_page.url_name == "audits:edit-audit-wcag-summary"


@pytest.mark.django_db
def test_get_next_platform_page_audit_with_pages():
    """Test get_next_platform_page returns each testable page in audit in turn"""
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create(
        home_page_url=HOME_PAGE_URL
    )
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    audit_pk: dict[str, int] = {"pk": wcag_audit.id}
    create_mandatory_pages_for_new_audit(wcag_audit=wcag_audit)
    wcag_page_initial_pdf: WcagPageInitial = WcagPageInitial.objects.get(
        wcag_audit=wcag_audit, page_type=WcagPageInitial.Type.PDF
    )
    wcag_page_initial_pdf.url = "https://test.com/pdf"
    wcag_page_initial_pdf.save()

    assert wcag_audit.testable_wcag_page_initials.count() == 2

    next_page: WcagPageInitial = wcag_audit.testable_wcag_page_initials[0]
    next_page_pk: dict[str, int] = {"pk": next_page.id}
    platform_page: PlatformPage = get_next_platform_page_wcag_page_initial(
        wcag_audit=wcag_audit
    )

    assert platform_page.url == reverse(
        "audits:edit-audit-page-checks", kwargs=next_page_pk
    )

    current_wcag_page_initial: WcagPageInitial = wcag_audit.testable_wcag_page_initials[
        0
    ]
    next_page: WcagPageInitial = wcag_audit.testable_wcag_page_initials[1]
    next_page_pk: dict[str, int] = {"pk": next_page.id}
    platform_page: PlatformPage = get_next_platform_page_wcag_page_initial(
        wcag_audit=wcag_audit, current_wcag_page_initial=current_wcag_page_initial
    )

    assert platform_page.url == reverse(
        "audits:edit-audit-page-checks", kwargs=next_page_pk
    )

    current_wcag_page_initial: WcagPageInitial = wcag_audit.testable_wcag_page_initials[
        1
    ]
    platform_page: PlatformPage = get_next_platform_page_wcag_page_initial(
        wcag_audit=wcag_audit, current_wcag_page_initial=current_wcag_page_initial
    )

    assert platform_page.url == reverse(
        "audits:edit-audit-wcag-summary", kwargs=audit_pk
    )


@pytest.mark.django_db
def test_get_next_platform_page_twelve_week_wcag_audit_with_pages():
    """
    Test get_next_platform_page_twelve_week returns platform page
    for each testable page (with errors) in audit in turn.
    """
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    twelve_week_wcag_audit: WcagAudit = create_retest_wcag_audit(
        initial_wcag_audit=initial_wcag_audit
    )
    audit_pk: dict[str, int] = {"pk": twelve_week_wcag_audit.id}
    for wcag_page_initial in (
        WcagPageInitial.objects.filter(wcag_audit=initial_wcag_audit)
        .exclude(page_type=WcagPageInitial.Type.HOME)
        .exclude(page_type=WcagPageInitial.Type.PDF)
    ):
        wcag_page_initial.url = ""
        wcag_page_initial.save()

    assert twelve_week_wcag_audit.retestable_wcag_page_retests.count() == 2

    for wcag_page_initial in initial_wcag_audit.testable_wcag_page_initials:
        for wcag_check_result_initial in wcag_page_initial.wcag_check_result_initials:
            wcag_check_result_initial.check_result_state = (
                WcagCheckResultInitial.Result.ERROR
            )
            wcag_check_result_initial.save()

    next_page: WcagPageRetest = twelve_week_wcag_audit.retestable_wcag_page_retests[0]
    next_page_pk: dict[str, int] = {"pk": next_page.id}
    platform_page: PlatformPage = get_next_platform_page_twelve_week(
        wcag_audit=twelve_week_wcag_audit
    )

    assert platform_page.url == reverse(
        "audits:edit-wcag-page-retest-check-results", kwargs=next_page_pk
    )

    current_page: WcagPageInitial = twelve_week_wcag_audit.retestable_wcag_page_retests[
        0
    ]
    next_page: WcagPageInitial = twelve_week_wcag_audit.retestable_wcag_page_retests[1]
    next_page_pk: dict[str, int] = {"pk": next_page.id}
    platform_page: PlatformPage = get_next_platform_page_twelve_week(
        wcag_audit=twelve_week_wcag_audit, current_page=current_page
    )

    assert platform_page.url == reverse(
        "audits:edit-wcag-page-retest-check-results", kwargs=next_page_pk
    )

    current_page: WcagPageRetest = twelve_week_wcag_audit.retestable_wcag_page_retests[
        1
    ]
    platform_page: PlatformPage = get_next_platform_page_twelve_week(
        wcag_audit=twelve_week_wcag_audit, current_page=current_page
    )

    assert platform_page.url == reverse(
        "audits:edit-audit-retest-wcag-summary", kwargs=audit_pk
    )


@pytest.mark.django_db
def test_get_next_platform_page_twelve_week_audit_with_no_errors():
    """
    Test get_next_platform_page_twelve_week returns expected platform page
    for website compliance decision when audit has no pages with errors.
    """
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    wcag_audit_pk: dict[str, int] = {"pk": wcag_audit.id}
    assert get_next_platform_page_twelve_week(wcag_audit=wcag_audit).url == reverse(
        "audits:edit-audit-retest-wcag-summary", kwargs=wcag_audit_pk
    )


@pytest.mark.django_db
def test_get_next_platform_page_twelve_week_audit_with_no_pages():
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    for wcag_page_initial in WcagPageInitial.objects.filter(wcag_audit=wcag_audit):
        wcag_page_initial.url = ""
        wcag_page_initial.save()

    platform_page: PlatformPage = get_next_platform_page_twelve_week(
        wcag_audit=wcag_audit
    )

    assert platform_page.url_name == "audits:edit-audit-retest-wcag-summary"


@pytest.mark.django_db
def test_get_next_platform_page_equality_body_wcag_audit_with_pages():
    """
    Test get_next_platform_page_equality_body returns platform page
    for each testable page (with errors) in audit in turn.
    """
    simplified_case: SimplifiedCase = create_simplified_case_and_full_test_results()
    initial_wcag_audit: WcagAudit = simplified_case.audit_overview.initial_wcag_audit
    equality_body_wcag_audit: WcagAudit = (
        simplified_case.audit_overview.last_equality_body_wcag_audit
    )
    audit_pk: dict[str, int] = {"pk": equality_body_wcag_audit.id}
    for wcag_page_initial in (
        WcagPageInitial.objects.filter(wcag_audit=initial_wcag_audit)
        .exclude(page_type=WcagPageInitial.Type.HOME)
        .exclude(page_type=WcagPageInitial.Type.PDF)
    ):
        wcag_page_initial.url = ""
        wcag_page_initial.save()

    assert equality_body_wcag_audit.retestable_wcag_page_retests.count() == 2

    for wcag_page_initial in initial_wcag_audit.testable_wcag_page_initials:
        for wcag_check_result_initial in wcag_page_initial.wcag_check_result_initials:
            wcag_check_result_initial.check_result_state = (
                WcagCheckResultInitial.Result.ERROR
            )
            wcag_check_result_initial.save()

    next_page: WcagPageRetest = equality_body_wcag_audit.retestable_wcag_page_retests[0]
    next_page_pk: dict[str, int] = {"pk": next_page.id}
    platform_page: PlatformPage = get_next_platform_page_equality_body(
        wcag_audit=equality_body_wcag_audit
    )

    assert platform_page.url == reverse(
        "audits:edit-equality-body-wcag-page-retest-check-results", kwargs=next_page_pk
    )

    current_page: WcagPageInitial = (
        equality_body_wcag_audit.retestable_wcag_page_retests[0]
    )
    next_page: WcagPageInitial = equality_body_wcag_audit.retestable_wcag_page_retests[
        1
    ]
    next_page_pk: dict[str, int] = {"pk": next_page.id}
    platform_page: PlatformPage = get_next_platform_page_equality_body(
        wcag_audit=equality_body_wcag_audit, current_page=current_page
    )

    assert platform_page.url == reverse(
        "audits:edit-equality-body-wcag-page-retest-check-results", kwargs=next_page_pk
    )

    current_page: WcagPageRetest = (
        equality_body_wcag_audit.retestable_wcag_page_retests[1]
    )
    platform_page: PlatformPage = get_next_platform_page_equality_body(
        wcag_audit=equality_body_wcag_audit, current_page=current_page
    )

    assert platform_page.url == reverse(
        "audits:edit-equality-body-retest-wcag-summary", kwargs=audit_pk
    )


@pytest.mark.django_db
def test_get_next_platform_page_equality_body_audit_with_no_pages():
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    for wcag_page_initial in WcagPageInitial.objects.filter(wcag_audit=wcag_audit):
        wcag_page_initial.url = ""
        wcag_page_initial.save()

    platform_page: PlatformPage = get_next_platform_page_equality_body(
        wcag_audit=wcag_audit
    )

    assert platform_page.url_name == "audits:edit-equality-body-retest-wcag-summary"


@pytest.mark.django_db
def test_get_next_platform_page_equality_body_audit_with_no_errors():
    """
    Test get_next_platform_page_equality_body returns expected platform page
    for website compliance decision when audit has no pages with errors.
    """
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    wcag_audit_pk: dict[str, int] = {"pk": wcag_audit.id}
    assert get_next_platform_page_equality_body(wcag_audit=wcag_audit).url == reverse(
        "audits:edit-equality-body-retest-wcag-summary", kwargs=wcag_audit_pk
    )


@pytest.mark.django_db
def test_other_wcag_page_initial_failed_wcag_check_result_initials():
    """
    Test other_wcag_page_initial_failed_wcag_check_result_initials returns a
    dictionary of all the failed WCAG check result initials entered for other pages
    """
    wcag_audit: WcagAudit = create_initial_wcag_audit()
    home_page: WcagPageInitial = WcagPageInitial.objects.get(
        wcag_audit=wcag_audit, page_type=WcagPageInitial.Type.HOME
    )
    extra_page: WcagPageInitial = WcagPageInitial.objects.create(
        wcag_audit=wcag_audit,
        page_type=WcagPageInitial.Type.EXTRA,
        url="https://example.com/extra",
    )
    WcagPageInitial.objects.create(
        wcag_audit=wcag_audit,
        page_type=WcagPageInitial.Type.EXTRA,
        url="https://example.com/extra2",
    )
    wcag_definition_manual: WcagDefinition = WcagDefinition.objects.filter(
        type=WcagDefinition.Type.MANUAL
    ).first()
    for wcag_page_initial in wcag_audit.html_wcag_page_initials:
        WcagCheckResultInitial.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_initial=wcag_page_initial,
            wcag_definition=wcag_definition_manual,
            type=wcag_definition_manual.type,
        )
        WcagCheckResultInitial.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_initial=wcag_page_initial,
            wcag_definition=wcag_definition_manual,
            type=wcag_definition_manual.type,
            check_result_state=WcagCheckResultInitial.Result.ERROR,
        )
    failed_check_results: dict[WcagDefinition, list[WcagCheckResultInitial]] = (
        other_wcag_page_initial_failed_wcag_check_result_initials(
            wcag_page_initial=extra_page
        )
    )

    assert len(home_page.failed_wcag_check_result_initials) == 1
    assert wcag_definition_manual in failed_check_results
    assert len(failed_check_results[wcag_definition_manual]) == 6

    assert (
        home_page.failed_wcag_check_result_initials[0]
        in failed_check_results[wcag_definition_manual]
    )


@pytest.mark.django_db
def test_update_published_report_data_updated_time():
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    audit_overview: AuditOverview = AuditOverview.objects.create(
        simplified_case=simplified_case
    )

    assert audit_overview.published_report_data_updated_time is None

    update_published_report_data_updated_time(wcag_audit=wcag_audit)

    assert audit_overview.published_report_data_updated_time is not None


@pytest.mark.django_db
def test_create_checkresults_for_wcag_audit_retest():
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.filter(
            wcag_audit=initial_wcag_audit,
        ).first()
    )
    wcag_check_result_initial.check_result_state = WcagCheckResultInitial.Result.ERROR
    wcag_check_result_initial.save()
    twelve_week_wcag_audit: WcagAudit = WcagAudit.objects.create(
        simplified_case=initial_wcag_audit.simplified_case,
        audit_round_type=WcagAudit.AuditRoundType.TWELVE_WEEK,
    )

    create_wcag_check_result_retests_for_wcag_audit(wcag_audit=twelve_week_wcag_audit)

    assert twelve_week_wcag_audit.wcag_check_result_retests.count() == 1
    assert (
        twelve_week_wcag_audit.wcag_check_result_retests.first().wcag_check_result_initial
        == wcag_check_result_initial
    )

    equality_body_wcag_audit: WcagAudit = WcagAudit.objects.create(
        simplified_case=initial_wcag_audit.simplified_case,
        audit_round_type=WcagAudit.AuditRoundType.EQUALITY_BODY,
    )

    create_wcag_check_result_retests_for_wcag_audit(wcag_audit=equality_body_wcag_audit)

    assert equality_body_wcag_audit.wcag_check_result_retests.count() == 1
    assert (
        equality_body_wcag_audit.wcag_check_result_retests.first().wcag_check_result_initial
        == wcag_check_result_initial
    )


@pytest.mark.django_db
def test_get_other_pages_with_retest_notes():
    """
    Test get_other_pages_with_retest_notes returns only other retest pages with notes
    """
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    twelve_week_wcag_audit: WcagAudit = create_retest_wcag_audit(
        initial_wcag_audit=initial_wcag_audit
    )
    wcag_page_retest: WcagPageRetest = WcagPageRetest.objects.get(
        wcag_audit=twelve_week_wcag_audit,
        wcag_page_initial__page_type=WcagPageInitial.Type.HOME,
    )
    wcag_page_retest.url = "https://example.com"
    wcag_page_retest.notes = "Primary"
    wcag_page_retest.save()
    other_page_with_retest_notes: WcagPageRetest = WcagPageRetest.objects.get(
        wcag_audit=twelve_week_wcag_audit,
        wcag_page_initial__page_type=WcagPageInitial.Type.CONTACT,
    )
    other_page_with_retest_notes.url = "https://example.com"
    other_page_with_retest_notes.notes = "Other"
    other_page_with_retest_notes.save()

    other_pages_with_retest_notes: list[WcagPageRetest] = (
        get_other_pages_with_retest_notes(wcag_page_retest=wcag_page_retest)
    )

    assert len(other_pages_with_retest_notes) == 1

    assert other_pages_with_retest_notes[0] == other_page_with_retest_notes


@pytest.mark.django_db
def test_get_audit_summary_context(rf):
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "show_failures_by_page" in context
    assert "show_all" in context
    assert "enable_12_week_ui" in context
    assert "initial_wcag_audit" in context
    assert "last_retest_wcag_audit" in context
    assert "initial_statement_audit" in context
    assert "last_retest_statement" in context
    assert "summary_wcag_check_results_by_page" in context
    assert "pages_with_retest_notes" in context
    assert "summary_wcag_check_results_by_wcag" in context
    assert "summary_statement_check_results" in context
    assert "summary_statement_check_results_by_type" in context
    assert "number_of_wcag_issues" in context
    assert "number_of_statement_issues" in context


@pytest.mark.django_db
def test_get_audit_summary_context_enable_12_week_ui(rf):
    """Test enable_12_week_ui set when a 12-week WCAG retest is provided"""
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "enable_12_week_ui" in context
    assert context["enable_12_week_ui"] is False

    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "enable_12_week_ui" in context
    assert context["enable_12_week_ui"] is True


@pytest.mark.django_db
def test_get_audit_summary_context_show_failures_by_page(rf):
    """Test show_failures_by_page set as expected"""
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "show_failures_by_page" in context
    assert context["show_failures_by_page"] is False

    request.GET = {"page-view": "true"}

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "show_failures_by_page" in context
    assert context["show_failures_by_page"] is True


@pytest.mark.django_db
def test_get_audit_summary_context_wcag_check_results_by_page(rf):
    """Test summary_wcag_check_results_by_page set as expected"""
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_page" in context
    assert context["summary_wcag_check_results_by_page"] == {}

    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.filter(
            wcag_audit=initial_wcag_audit,
        ).first()
    )
    wcag_check_result_initial.check_result_state = WcagCheckResultInitial.Result.ERROR
    wcag_check_result_initial.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_page" in context

    summary_wcag_check_results_by_page: dict[WcagPageInitial, Any] = context[
        "summary_wcag_check_results_by_page"
    ]

    assert (
        wcag_check_result_initial.wcag_page_initial
        in summary_wcag_check_results_by_page
    )
    assert (
        len(
            summary_wcag_check_results_by_page[
                wcag_check_result_initial.wcag_page_initial
            ]
        )
        == 1
    )
    assert (
        summary_wcag_check_results_by_page[wcag_check_result_initial.wcag_page_initial][
            0
        ].initial_result
        == wcag_check_result_initial
    )


@pytest.mark.django_db
def test_get_audit_summary_context_wcag_check_results_missing_page(rf):
    """
    Test summary_wcag_check_results_by_page does not include results for page
    marked as missing at 12-weeks
    """
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_page" in context
    assert context["summary_wcag_check_results_by_page"] == {}

    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.filter(
            wcag_audit=initial_wcag_audit,
        ).first()
    )
    wcag_check_result_initial.check_result_state = WcagCheckResultInitial.Result.ERROR
    wcag_check_result_initial.save()
    wcag_page_retest: WcagPageRetest = WcagPageRetest.objects.get(
        wcag_page_initial=wcag_check_result_initial.wcag_page_initial
    )
    wcag_page_retest.page_missing_date = TODAY
    wcag_page_retest.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_page" in context

    summary_wcag_check_results_by_page: dict[WcagPageInitial, Any] = context[
        "summary_wcag_check_results_by_page"
    ]

    assert (
        wcag_check_result_initial.wcag_page_initial
        not in summary_wcag_check_results_by_page
    )


@pytest.mark.django_db
def test_get_audit_summary_context_pages_with_retest_notes(rf):
    """Test pages_with_retest_notes set as expected"""
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    twelve_week_wcag_audit: WcagAudit = create_retest_wcag_audit(
        initial_wcag_audit=initial_wcag_audit
    )
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert context["pages_with_retest_notes"].exists() is False

    wcag_page_retest: WcagPageRetest = WcagPageRetest.objects.get(
        wcag_audit=twelve_week_wcag_audit,
        wcag_page_initial__page_type=WcagPageInitial.Type.HOME,
    )
    wcag_page_retest.notes = "Note"
    wcag_page_retest.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "pages_with_retest_notes" in context
    assert context["pages_with_retest_notes"].exists() is True
    assert context["pages_with_retest_notes"].first() == wcag_page_retest


@pytest.mark.django_db
def test_get_audit_summary_context_wcag_check_results_by_wcag(rf):
    """Test summary_wcag_check_results_by_wcag set as expected"""
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_wcag" in context
    assert context["summary_wcag_check_results_by_wcag"] == {}

    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.filter(
            wcag_audit=initial_wcag_audit,
        ).first()
    )
    wcag_check_result_initial.check_result_state = WcagCheckResultInitial.Result.ERROR
    wcag_check_result_initial.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_wcag" in context

    summary_wcag_check_results_by_wcag: dict[WcagPageInitial, Any] = context[
        "summary_wcag_check_results_by_wcag"
    ]

    assert (
        wcag_check_result_initial.wcag_definition in summary_wcag_check_results_by_wcag
    )
    assert (
        len(
            summary_wcag_check_results_by_wcag[
                wcag_check_result_initial.wcag_definition
            ]
        )
        == 1
    )
    assert (
        summary_wcag_check_results_by_wcag[wcag_check_result_initial.wcag_definition][
            0
        ].initial_result
        == wcag_check_result_initial
    )


@pytest.mark.django_db
def test_get_audit_summary_context_unfixed_audit_failures(rf):
    """Test fixed results are not returned when show_all URL paremeter not set"""
    request: HttpRequest = rf.get("/")
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.filter(
            wcag_audit=initial_wcag_audit,
        ).first()
    )
    wcag_check_result_initial.check_result_state = WcagCheckResultInitial.Result.ERROR
    wcag_check_result_initial.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_wcag" in context

    summary_wcag_check_results_by_wcag: dict[WcagPageInitial, Any] = context[
        "summary_wcag_check_results_by_wcag"
    ]

    assert (
        len(
            summary_wcag_check_results_by_wcag[
                wcag_check_result_initial.wcag_definition
            ]
        )
        == 1
    )
    assert (
        summary_wcag_check_results_by_wcag[wcag_check_result_initial.wcag_definition][
            0
        ].initial_result
        == wcag_check_result_initial
    )

    assert "summary_wcag_check_results_by_page" in context

    summary_wcag_check_results_by_page: dict[WcagPageInitial, Any] = context[
        "summary_wcag_check_results_by_page"
    ]

    assert (
        wcag_check_result_initial.wcag_page_initial
        in summary_wcag_check_results_by_page
    )
    assert (
        len(
            summary_wcag_check_results_by_page[
                wcag_check_result_initial.wcag_page_initial
            ]
        )
        == 1
    )
    assert (
        summary_wcag_check_results_by_page[wcag_check_result_initial.wcag_page_initial][
            0
        ].initial_result
        == wcag_check_result_initial
    )

    assert "number_of_wcag_issues" in context
    assert context["number_of_wcag_issues"] == 1

    wcag_check_result_retest: WcagCheckResultRetest = WcagCheckResultRetest.objects.get(
        wcag_check_result_initial=wcag_check_result_initial
    )
    wcag_check_result_retest.retest_state = WcagCheckResultRetest.RetestResult.FIXED
    wcag_check_result_retest.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "summary_wcag_check_results_by_wcag" in context
    assert context["summary_wcag_check_results_by_wcag"] == {}
    assert "summary_wcag_check_results_by_page" in context
    assert context["summary_wcag_check_results_by_page"] == {}
    assert "number_of_wcag_issues" in context
    assert context["number_of_wcag_issues"] == 0


@pytest.mark.django_db
def test_get_audit_summary_context_issue_counts(rf):
    """Test counting of issues for Test summary page"""
    request: HttpRequest = rf.get("/")
    request.GET = {"show-all": "true"}
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    simplified_case: SimplifiedCase = initial_wcag_audit.simplified_case
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit(
        simplified_case=simplified_case
    )
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)
    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.filter(
            wcag_audit=initial_wcag_audit,
        ).first()
    )
    wcag_check_result_initial.check_result_state = WcagCheckResultInitial.Result.ERROR
    wcag_check_result_initial.save()
    wcag_check_result_retest: WcagCheckResultRetest = WcagCheckResultRetest.objects.get(
        wcag_check_result_initial=wcag_check_result_initial
    )
    wcag_check_result_retest.retest_state = WcagCheckResultRetest.RetestResult.FIXED
    wcag_check_result_retest.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "number_of_wcag_issues" in context
    assert context["number_of_wcag_issues"] == 1
    assert "number_of_statement_issues" in context
    assert context["number_of_statement_issues"] == 3

    for statement_check_result_initial in StatementCheckResult.objects.filter(
        type=StatementCheck.Type.OVERVIEW
    ):
        statement_check_result_initial.check_result_state = (
            StatementCheckResult.Result.YES
        )
        statement_check_result_initial.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=simplified_case,
    )

    assert "number_of_statement_issues" in context
    assert context["number_of_statement_issues"] == 44


@pytest.mark.django_db
def test_get_audit_summary_context_statement_check_results_by_type(rf):
    """Test statement check results grouped by type"""
    request: HttpRequest = rf.get("/")
    request.GET = {"show-all": "true"}
    initial_wcag_audit: WcagAudit = create_initial_wcag_audit()
    create_retest_wcag_audit(initial_wcag_audit=initial_wcag_audit)
    initial_statement_audit: StatementAudit = create_initial_statement_audit()
    create_retest_statement_audit(initial_statement_audit=initial_statement_audit)

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=initial_statement_audit.simplified_case,
    )

    assert "summary_statement_check_results_by_type" in context

    summary_statement_check_results_by_type: dict[
        str, QuerySet[StatementCheckResult]
    ] = context["summary_statement_check_results_by_type"]

    assert "overview" in summary_statement_check_results_by_type
    assert len(summary_statement_check_results_by_type["overview"]) == 1

    statement_check_result_initial_overview: StatementCheckResult = (
        StatementCheckResult.objects.get(
            statement_audit=initial_statement_audit, type=StatementCheck.Type.OVERVIEW
        )
    )
    request.GET = {}

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=initial_statement_audit.simplified_case,
    )

    assert "summary_statement_check_results_by_type" in context
    assert context["summary_statement_check_results_by_type"] == {}

    statement_check_result_initial_overview.check_result_state = (
        StatementCheckResult.Result.NO
    )
    statement_check_result_initial_overview.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=initial_statement_audit.simplified_case,
    )

    assert "summary_statement_check_results_by_type" in context

    summary_statement_check_results_by_type: dict[
        str, QuerySet[StatementCheckResult]
    ] = context["summary_statement_check_results_by_type"]

    assert "overview" in summary_statement_check_results_by_type
    assert len(summary_statement_check_results_by_type["overview"]) == 1

    twelve_week_statement_check_result: StatementCheckResult = (
        statement_check_result_initial_overview.twelve_week_retest
    )
    twelve_week_statement_check_result.check_result_state = (
        StatementCheckResult.Result.YES
    )
    twelve_week_statement_check_result.save()

    context: dict[str, Any] = get_audit_summary_context(
        request=request,
        simplified_case=initial_statement_audit.simplified_case,
    )

    assert "summary_statement_check_results_by_type" in context

    summary_statement_check_results_by_type: dict[
        str, QuerySet[StatementCheckResult]
    ] = context["summary_statement_check_results_by_type"]

    assert "overview" not in summary_statement_check_results_by_type


@pytest.mark.django_db
def test_add_to_wcag_check_result_initial_notes_history():
    """
    Test add_to_wcag_check_result_initial_notes_history creates an entry with the correct
    notes and logged in user.
    """
    user: User = User.objects.create(
        username="johnsmith", first_name="John", last_name="Smith"
    )
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    WcagDefinition.objects.all().delete()
    wcag_definition: WcagDefinition = WcagDefinition.objects.create(
        type=WcagDefinition.Type.MANUAL, name=WCAG_TYPE_MANUAL_NAME
    )
    wcag_page_initial: WcagPageInitial = WcagPageInitial.objects.create(
        wcag_audit=wcag_audit,
        page_type=WcagPageInitial.Type.HOME,
        url="https://example.com",
    )
    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_initial=wcag_page_initial,
            wcag_definition=wcag_definition,
            type=wcag_definition.type,
            notes=OLD_CHECK_RESULT_NOTES,
        )
    )

    wcag_check_result_initial.notes = NEW_CHECK_RESULT_NOTES

    add_to_wcag_check_result_initial_notes_history(
        wcag_check_result_initial=wcag_check_result_initial, user=user
    )

    wcag_check_result_initial_notes_history: WcagCheckResultInitialNotesHistory = (
        WcagCheckResultInitialNotesHistory.objects.get(
            wcag_check_result_initial=wcag_check_result_initial
        )
    )

    assert wcag_check_result_initial_notes_history.notes == NEW_CHECK_RESULT_NOTES
    assert wcag_check_result_initial_notes_history.created_by == user


@pytest.mark.django_db
def test_add_to_wcag_check_result_initial_notes_history_changed():
    """
    Test add_to_wcag_check_result_initial_notes_history creates an entry only if the
    notes have changed.
    """
    user: User = User.objects.create(
        username="johnsmith", first_name="John", last_name="Smith"
    )
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    WcagDefinition.objects.all().delete()
    wcag_definition: WcagDefinition = WcagDefinition.objects.create(
        type=WcagDefinition.Type.MANUAL, name=WCAG_TYPE_MANUAL_NAME
    )
    wcag_page_initial: WcagPageInitial = WcagPageInitial.objects.create(
        wcag_audit=wcag_audit,
        page_type=WcagPageInitial.Type.HOME,
        url="https://example.com",
    )
    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_initial=wcag_page_initial,
            wcag_definition=wcag_definition,
            type=wcag_definition.type,
            notes=OLD_CHECK_RESULT_NOTES,
        )
    )

    add_to_wcag_check_result_initial_notes_history(
        wcag_check_result_initial=wcag_check_result_initial, user=user
    )

    assert WcagCheckResultInitialNotesHistory.objects.all().count() == 0

    wcag_check_result_initial.notes = NEW_CHECK_RESULT_NOTES

    add_to_wcag_check_result_initial_notes_history(
        wcag_check_result_initial=wcag_check_result_initial, user=user
    )

    assert WcagCheckResultInitialNotesHistory.objects.all().count() == 1


@pytest.mark.django_db
def test_add_to_wcag_check_result_restest_notes_history():
    """
    Test add_to_wcag_check_result_restest_notes_history creates an entry with the correct
    retest notes, retest state and logged in user.
    """
    user: User = User.objects.create(
        username="johnsmith", first_name="John", last_name="Smith"
    )
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    WcagDefinition.objects.all().delete()
    wcag_definition: WcagDefinition = WcagDefinition.objects.create(
        type=WcagDefinition.Type.MANUAL, name=WCAG_TYPE_MANUAL_NAME
    )
    wcag_page_initial: WcagPageInitial = WcagPageInitial.objects.create(
        wcag_audit=wcag_audit,
        page_type=WcagPageInitial.Type.HOME,
        url="https://example.com",
    )
    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_initial=wcag_page_initial,
            wcag_definition=wcag_definition,
            type=wcag_definition.type,
            check_result_state=WcagCheckResultInitial.Result.ERROR,
            notes=OLD_RETEST_NOTES,
        )
    )
    wcag_page_retest: WcagPageRetest = WcagPageRetest.objects.create(
        wcag_audit=wcag_audit,
        wcag_page_initial=wcag_page_initial,
    )
    wcag_check_result_retest: WcagCheckResultRetest = (
        WcagCheckResultRetest.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_retest=wcag_page_retest,
            wcag_check_result_initial=wcag_check_result_initial,
            wcag_definition=wcag_check_result_initial.wcag_definition,
            retest_state=WcagCheckResultRetest.RetestResult.FIXED,
            notes=NEW_RETEST_NOTES,
        )
    )

    add_to_wcag_check_result_restest_notes_history(
        wcag_check_result_retest=wcag_check_result_retest,
        user=user,
        new_check_result_retest=True,
    )

    wcag_check_result_retest_notes_history: WcagCheckResultRetestNotesHistory = (
        WcagCheckResultRetestNotesHistory.objects.get(
            wcag_check_result_retest=wcag_check_result_retest
        )
    )

    assert wcag_check_result_retest_notes_history.notes == NEW_RETEST_NOTES
    assert wcag_check_result_retest_notes_history.created_by == user


@pytest.mark.django_db
def test_add_to_wcag_check_result_restest_notes_history_changed():
    """
    Test add_to_wcag_check_result_restest_notes_history creates an entry only if the
    retest notes have changed.
    """
    user: User = User.objects.create(
        username="johnsmith", first_name="John", last_name="Smith"
    )
    simplified_case: SimplifiedCase = SimplifiedCase.objects.create()
    wcag_audit: WcagAudit = WcagAudit.objects.create(simplified_case=simplified_case)
    WcagDefinition.objects.all().delete()
    wcag_definition: WcagDefinition = WcagDefinition.objects.create(
        type=WcagDefinition.Type.MANUAL, name=WCAG_TYPE_MANUAL_NAME
    )
    wcag_page_initial: WcagPageInitial = WcagPageInitial.objects.create(
        wcag_audit=wcag_audit,
        page_type=WcagPageInitial.Type.HOME,
        url="https://example.com",
    )
    wcag_check_result_initial: WcagCheckResultInitial = (
        WcagCheckResultInitial.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_initial=wcag_page_initial,
            wcag_definition=wcag_definition,
            type=wcag_definition.type,
            check_result_state=WcagCheckResultInitial.Result.ERROR,
            notes=OLD_RETEST_NOTES,
        )
    )
    wcag_page_retest: WcagPageRetest = WcagPageRetest.objects.create(
        wcag_audit=wcag_audit,
        wcag_page_initial=wcag_page_initial,
    )
    wcag_check_result_retest: WcagCheckResultRetest = (
        WcagCheckResultRetest.objects.create(
            wcag_audit=wcag_audit,
            wcag_page_retest=wcag_page_retest,
            wcag_check_result_initial=wcag_check_result_initial,
            wcag_definition=wcag_check_result_initial.wcag_definition,
            retest_state=WcagCheckResultRetest.RetestResult.FIXED,
            notes=OLD_RETEST_NOTES,
        )
    )

    add_to_wcag_check_result_restest_notes_history(
        wcag_check_result_retest=wcag_check_result_retest, user=user
    )

    assert WcagCheckResultRetestNotesHistory.objects.all().count() == 0

    wcag_check_result_retest.notes = NEW_RETEST_NOTES

    add_to_wcag_check_result_restest_notes_history(
        wcag_check_result_retest=wcag_check_result_retest, user=user
    )

    assert WcagCheckResultRetestNotesHistory.objects.all().count() == 1
