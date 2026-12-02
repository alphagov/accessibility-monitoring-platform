"""
Tests for detailed models
"""

from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from ...common.models import Boolean
from ...simplified.models import SimplifiedCase
from ..models import Contact, DetailedCase, DetailedCaseHistory, ZendeskTicket

ORGANISATION_NAME: str = "Organisation Name"
WEBSITE_NAME: str = "Website Name"
HOME_PAGE_URL: str = "http://example.com"
EXPECTED_FORMATTED_CONTACTS: str = """Name 2
Job title 2
email2
Information 2

Name 1
Job title 1
email1
Information 1
"""
CONTACT_DETAILS: str = "Contact details"
CONTACT_NAME: str = "Contact Name"


@pytest.mark.django_db
def test_detailed_case_testing_type():
    assert DetailedCase().testing_type == DetailedCase.TestType.DETAILED


@pytest.mark.django_db
def test_detailed_case_identifier():
    """Test DetailedCase.case_identifier"""
    detailed_case: DetailedCase = DetailedCase.objects.create()

    assert detailed_case.case_identifier == "#D-1"


@pytest.mark.django_db
def test_detailed_case_title():
    """Test DetailedCase.title"""
    detailed_case: DetailedCase = DetailedCase.objects.create(
        organisation_name=ORGANISATION_NAME
    )

    assert detailed_case.title == f"{ORGANISATION_NAME} &nbsp;|&nbsp; #D-1"

    detailed_case.website_name = WEBSITE_NAME
    detailed_case.save()

    assert (
        detailed_case.title
        == f"{WEBSITE_NAME} &nbsp;|&nbsp; {ORGANISATION_NAME} &nbsp;|&nbsp; #D-1"
    )


@pytest.mark.django_db
def test_detailed_history_get_absolute_url():
    """Test DetailedCaseHistory.get_absolute_url"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    detailed_case_history: DetailedCaseHistory = DetailedCaseHistory.objects.create(
        detailed_case=detailed_case,
        event_type=DetailedCaseHistory.EventType.STATUS,
        created_by=user,
    )

    assert detailed_case_history.get_absolute_url() == reverse(
        "detailed:edit-case-note", kwargs={"pk": detailed_case_history.id}
    )


@pytest.mark.django_db
def test_detailed_case_status_history_relevant():
    """Test DetailedCase.status_history returns only relevant events"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    detailed_case_history_status: DetailedCaseHistory = (
        DetailedCaseHistory.objects.create(
            detailed_case=detailed_case,
            event_type=DetailedCaseHistory.EventType.STATUS,
            created_by=user,
        )
    )
    detailed_case_history_note: DetailedCaseHistory = (
        DetailedCaseHistory.objects.create(
            detailed_case=detailed_case,
            event_type=DetailedCaseHistory.EventType.NOTE,
            created_by=user,
        )
    )

    assert detailed_case_history_status in detailed_case.status_history()
    assert detailed_case_history_note not in detailed_case.status_history()


@pytest.mark.django_db
def test_detailed_case_case_history_undeleted():
    """Test DetailedCase.case_history returns only undeleted events"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    detailed_case_history_status: DetailedCaseHistory = (
        DetailedCaseHistory.objects.create(
            detailed_case=detailed_case,
            event_type=DetailedCaseHistory.EventType.STATUS,
            created_by=user,
        )
    )
    detailed_case_history_note: DetailedCaseHistory = (
        DetailedCaseHistory.objects.create(
            detailed_case=detailed_case,
            event_type=DetailedCaseHistory.EventType.NOTE,
            created_by=user,
            is_deleted=True,
        )
    )

    assert detailed_case_history_status in detailed_case.case_history()
    assert detailed_case_history_note not in detailed_case.case_history()


@pytest.mark.django_db
def test_detailed_case_most_recent_case_note():
    """Test DetailedCase.most_recent_case_note returns the most recent note"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    DetailedCaseHistory.objects.create(
        detailed_case=detailed_case,
        event_type=DetailedCaseHistory.EventType.NOTE,
        created_by=user,
    )
    detailed_case_history_last: DetailedCaseHistory = (
        DetailedCaseHistory.objects.create(
            detailed_case=detailed_case,
            event_type=DetailedCaseHistory.EventType.NOTE,
            created_by=user,
        )
    )

    assert detailed_case.most_recent_case_note == detailed_case_history_last


@pytest.mark.django_db
def test_detailed_case_contacts():
    """Test DetailedCase.contacts returns the contacts"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    contact: Contact = Contact.objects.create(
        detailed_case=detailed_case, created_by=user
    )

    assert list(detailed_case.contacts) == [contact]


@pytest.mark.django_db
def test_detailed_case_preferred_contacts():
    """Test DetailedCase.preferred_contacts returns the preferred contacts"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    Contact.objects.create(detailed_case=detailed_case, created_by=user)
    preferred_contact: Contact = Contact.objects.create(
        detailed_case=detailed_case, created_by=user, preferred=Contact.Preferred.YES
    )

    assert list(detailed_case.preferred_contacts) == [preferred_contact]


@pytest.mark.django_db
def test_detailed_case_history_saves_detailed_case_status():
    """Test DetailedCaseiHistory saves the current DetailedCase status"""
    detailed_case: DetailedCase = DetailedCase.objects.create(
        status=DetailedCase.Status.REVIEWING_CHANGES
    )
    user: User = User.objects.create()
    detailed_case_history: DetailedCaseHistory = DetailedCaseHistory.objects.create(
        detailed_case=detailed_case,
        event_type=DetailedCaseHistory.EventType.NOTE,
        created_by=user,
    )

    assert (
        detailed_case_history.detailed_case_status
        == DetailedCase.Status.REVIEWING_CHANGES
    )


def test_contact_str():
    """Test Contact.__str__()"""
    contact: Contact = Contact(name="Contact Name", contact_details="name@example.com")

    assert str(contact) == "Contact Name name@example.com"


@pytest.mark.django_db
def test_zendesk_id_within_case():
    """
    Test that ZendeskTicket.id_within_case is set to number of Zendesk tickets in case
    or id from Zendesk URL
    """
    detailed_case: DetailedCase = DetailedCase.objects.create()
    zendesk_ticket: ZendeskTicket = ZendeskTicket.objects.create(
        detailed_case=detailed_case, url="https://non-zendesk-url"
    )

    assert zendesk_ticket.id_within_case == 1

    zendesk_ticket.url = "https://govuk.zendesk.com/agent/tickets/1234567"
    zendesk_ticket.save()

    assert zendesk_ticket.id_within_case == 1234567


@pytest.mark.parametrize(
    "previous_case_url, previous_case_identifier",
    [
        ("https://...gov.uk/simplified/1/view/", "#S-1"),
        ("https://...gov.uk/detailed/1/case-detail/", "#D-1"),
        ("", None),
        ("https://...gov.uk/audit/191/view/", None),
    ],
)
@pytest.mark.django_db
def test_previous_case_identifier(previous_case_url, previous_case_identifier):
    """Test previous case identifier derived from url"""
    if "detailed" in previous_case_url:
        DetailedCase.objects.create()
    else:
        SimplifiedCase.objects.create()

    detailed_case: DetailedCase = DetailedCase.objects.create(
        previous_case_url=previous_case_url
    )

    assert detailed_case.previous_case_identifier == previous_case_identifier


@pytest.mark.django_db
def test_detailed_case_equality_body_export_contact_details():
    """Test that contacts fields values are contatenated"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    Contact.objects.create(
        detailed_case=detailed_case,
        created_by=user,
        name="Name 1",
        job_title="Job title 1",
        contact_details="email1",
        information="Information 1",
    ),
    Contact.objects.create(
        detailed_case=detailed_case,
        created_by=user,
        name="Name 2",
        job_title="Job title 2",
        contact_details="email2",
        information="Information 2",
    ),

    assert (
        detailed_case.equality_body_export_contact_details
        == EXPECTED_FORMATTED_CONTACTS
    )


def test_detailed_case_report_acknowledged_yes_no():
    """Test the DetailedCase.report_acknowledged_yes_no"""

    assert DetailedCase().report_acknowledged_yes_no == "No"
    assert (
        DetailedCase(
            report_acknowledged_date=date(2020, 1, 1)
        ).report_acknowledged_yes_no
        == "Yes"
    )
    assert (
        DetailedCase(
            report_acknowledged_date=date(2020, 1, 1),
            no_psb_contact=Boolean.YES,
        ).report_acknowledged_yes_no
        == "No"
    )


def test_detailed_case_number_of_issues_fixed():
    """Test the DetailedCase.number_of_issues_fixed"""

    assert DetailedCase().number_of_issues_fixed is None
    assert (
        DetailedCase(initial_total_number_of_issues=50).number_of_issues_fixed is None
    )
    assert (
        DetailedCase(
            initial_total_number_of_issues=50, retest_total_number_of_issues=0
        ).number_of_issues_fixed
        == 50
    )
    assert (
        DetailedCase(
            initial_total_number_of_issues=50, retest_total_number_of_issues=20
        ).number_of_issues_fixed
        == 30
    )
    assert (
        DetailedCase(
            initial_total_number_of_issues=50, retest_total_number_of_issues=60
        ).number_of_issues_fixed
        == -10
    )


def test_detailed_case_percentage_of_issues_fixed():
    """Test the DetailedCase.percentage_of_issues_fixed"""

    assert DetailedCase().percentage_of_issues_fixed is None
    assert (
        DetailedCase(initial_total_number_of_issues=50).percentage_of_issues_fixed
        is None
    )
    assert (
        DetailedCase(
            initial_total_number_of_issues=50, retest_total_number_of_issues=20
        ).percentage_of_issues_fixed
        == 60
    )
    assert (
        DetailedCase(
            initial_total_number_of_issues=50, retest_total_number_of_issues=60
        ).percentage_of_issues_fixed
        == -20
    )
    assert (
        DetailedCase(
            initial_total_number_of_issues=50, retest_total_number_of_issues=0
        ).percentage_of_issues_fixed
        == 100
    )


def test_detailed_case_equality_body_export_statement_found_at_retest():
    """Test the DetailedCase.equality_body_export_statement_found_at_retest"""

    assert DetailedCase().equality_body_export_statement_found_at_retest == "No"
    assert (
        DetailedCase(
            retest_statement_compliance_state=DetailedCase.StatementCompliance.COMPLIANT
        ).equality_body_export_statement_found_at_retest
        == "Yes"
    )
    assert (
        DetailedCase(
            retest_statement_compliance_state=DetailedCase.StatementCompliance.NOT_COMPLIANT
        ).equality_body_export_statement_found_at_retest
        == "Yes"
    )
    assert (
        DetailedCase(
            retest_statement_compliance_state=DetailedCase.StatementCompliance.NO_STATEMENT
        ).equality_body_export_statement_found_at_retest
        == "No"
    )
    assert (
        DetailedCase(
            retest_statement_compliance_state=DetailedCase.StatementCompliance.UNKNOWN
        ).equality_body_export_statement_found_at_retest
        == "No"
    )


@pytest.mark.django_db
def test_contact_exists():
    """Test DetailedCase.contact_exists is working"""
    detailed_case: DetailedCase = DetailedCase.objects.create()

    assert detailed_case.contact_exists is False

    user: User = User.objects.create()
    Contact.objects.create(detailed_case=detailed_case, created_by=user)

    assert detailed_case.contact_exists is True


@pytest.mark.django_db
def test_manage_contacts_url():
    """Test DetailedCase.manage_contacts_url is working"""
    detailed_case: DetailedCase = DetailedCase.objects.create()

    assert detailed_case.manage_contacts_url == "/detailed/1/manage-contact-details/"


@pytest.mark.django_db
def test_contact_email():
    """Test Contact.email is working"""
    detailed_case: DetailedCase = DetailedCase.objects.create()
    user: User = User.objects.create()
    contact: Contact = Contact.objects.create(
        detailed_case=detailed_case, created_by=user, contact_details=CONTACT_DETAILS
    )

    assert contact.email == CONTACT_DETAILS


@pytest.mark.django_db
def test_email_template_list_url():
    """Test DetailedCase.email_template_list_url is working"""
    detailed_case: DetailedCase = DetailedCase.objects.create()

    assert detailed_case.email_template_list_url == "/detailed/1/email-template-list/"


@pytest.mark.django_db
def test_email_template_preview_url_name():
    """Test DetailedCase.email_template_preview_url_name is working"""
    detailed_case: DetailedCase = DetailedCase.objects.create()

    assert (
        detailed_case.email_template_preview_url_name
        == "detailed:email-template-preview"
    )


def test_target_of_test_first_mention():
    """Test DetailedCase.target_of_test_first_mention"""
    assert (
        DetailedCase(
            website_name=WEBSITE_NAME, home_page_url=HOME_PAGE_URL
        ).target_of_test_first_mention
        == 'Website Name website <a href="http://example.com">http://example.com</a>'
    )
    assert (
        DetailedCase(
            home_page_url=HOME_PAGE_URL, service_type=DetailedCase.ServiceType.WEBSITE
        ).target_of_test_first_mention
        == 'website <a href="http://example.com">http://example.com</a>'
    )
    assert (
        DetailedCase(
            home_page_url=HOME_PAGE_URL, service_type=DetailedCase.ServiceType.SERVICE
        ).target_of_test_first_mention
        == 'service on <a href="http://example.com">http://example.com</a>'
    )


def test_target_of_test_subsequent_mention():
    """Test DetailedCase.target_of_test_subsequent_mention"""
    assert (
        DetailedCase(
            service_type=DetailedCase.ServiceType.WEBSITE
        ).target_of_test_subsequent_mention
        == "website"
    )
    assert (
        DetailedCase(
            service_type=DetailedCase.ServiceType.SERVICE
        ).target_of_test_subsequent_mention
        == "service"
    )


@pytest.mark.django_db
def test_preferred_contact_name():
    """Test DetailedCase.preferred_contact_name is working"""
    detailed_case: DetailedCase = DetailedCase.objects.create(
        organisation_name=ORGANISATION_NAME
    )

    assert detailed_case.preferred_contact_name == ORGANISATION_NAME

    user: User = User.objects.create()
    Contact.objects.create(
        detailed_case=detailed_case,
        name=CONTACT_NAME,
        preferred=Contact.Preferred.YES,
        created_by=user,
    )

    assert detailed_case.preferred_contact_name == CONTACT_NAME
