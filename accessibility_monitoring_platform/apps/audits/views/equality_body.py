"""Views for equality body-requested testing"""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse

from ...common.sitemap import get_platform_page_by_url_name
from ...simplified.models import SimplifiedCase
from ...simplified.utils import record_simplified_model_create_event
from ..forms import WcagAuditRetestMetadataUpdateForm, WcagAuditRetestPagesUpdateForm
from ..models import StatementAudit, StatementPage, WcagAudit, WcagPageRetest
from ..utils import (
    create_statement_audit_and_check_results,
    create_wcag_check_result_retests_for_wcag_audit,
    get_next_platform_page_equality_body,
)
from .base import DeleteStatementPageUpdateView
from .twelve_week import (
    NextTwelveWeekWcagAuditUpdateView,
    TwelveWeekAddStatementPageUpdateView,
    WcagAuditTwelveWeekRetestMetadataUpdateView,
    WcagAuditTwelveWeekRetestPagesView,
    WcagPageRetestCheckResultsUpdateView,
)


def create_equality_body_retest(request: HttpRequest, case_id: int) -> HttpResponse:
    """
    Create retest requested by equality body.

    Args:
        request (HttpRequest): Django HttpRequest
        case_id (int): Id of parent case

    Returns:
        HttpResponse: Django HttpResponse
    """
    simplified_case: SimplifiedCase = get_object_or_404(SimplifiedCase, id=case_id)
    wcag_audit: WcagAudit = WcagAudit.objects.create(
        simplified_case=simplified_case,
        audit_round_type=WcagAudit.AuditRoundType.EQUALITY_BODY,
    )
    record_simplified_model_create_event(
        user=request.user, model_object=wcag_audit, simplified_case=simplified_case
    )
    create_wcag_check_result_retests_for_wcag_audit(wcag_audit=wcag_audit)
    statement_audit: StatementAudit = create_statement_audit_and_check_results(
        audit_overview=simplified_case.audit_overview,
        audit_round_type=StatementAudit.AuditRoundType.EQUALITY_BODY,
    )
    record_simplified_model_create_event(
        user=request.user,
        model_object=statement_audit,
        simplified_case=simplified_case,
    )
    return redirect(
        reverse(
            "audits:edit-equality-body-retest-metadata", kwargs={"pk": wcag_audit.id}
        )
    )


class WcagAuditEqualityBodyRetestMetadataUpdateView(
    WcagAuditTwelveWeekRetestMetadataUpdateView
):

    form_class: type[WcagAuditRetestMetadataUpdateForm] = (
        WcagAuditRetestMetadataUpdateForm
    )
    template_name: str = "audits/forms/retest_metadata.html"

    def get_next_platform_page(self):
        wcag_audit: WcagAudit = self.object
        return get_platform_page_by_url_name(
            url_name="audits:edit-equality-body-retest-pages", instance=wcag_audit
        )


class WcagAuditEqualityBodyRetestPagesView(WcagAuditTwelveWeekRetestPagesView):

    form_class: type[WcagAuditRetestPagesUpdateForm] = WcagAuditRetestPagesUpdateForm

    def get_next_platform_page(self):
        wcag_audit: WcagAudit = self.object
        return get_next_platform_page_equality_body(wcag_audit=wcag_audit)


class WcagPageEqualityBodyRetestCheckResultsUpdateView(
    WcagPageRetestCheckResultsUpdateView
):

    def get_next_platform_page(self):
        wcag_page_retest: WcagPageRetest = self.object
        return get_next_platform_page_equality_body(
            wcag_audit=wcag_page_retest.wcag_audit, current_page=wcag_page_retest
        )


class NextEqualityBodyWcagAuditUpdateView(NextTwelveWeekWcagAuditUpdateView):
    template_name: str = "audits/forms/next_equality_body_wcag_audit.html"
    audit_round_type: WcagAudit.AuditRoundType = WcagAudit.AuditRoundType.EQUALITY_BODY

    def get_success_url(self) -> str:
        return reverse(
            "audits:edit-equality-body-retest-metadata",
            kwargs={"pk": self.new_retest_wcag_audit.id},
        )


class EqualityBodyAddStatementPageUpdateView(TwelveWeekAddStatementPageUpdateView):
    template_name: str = "audits/forms/equality_body_add_statement_link.html"


class EqualityBodyDeleteStatementPageUpdateView(DeleteStatementPageUpdateView):
    template_name: str = "audits/forms/equality_body_statement_page_delete.html"

    def get_success_url(self) -> str:
        """Return to the list of statement links"""
        statement_page: StatementPage = self.object
        return reverse(
            "audits:edit-equality-body-retest-statement-pages",
            kwargs={
                "pk": statement_page.audit_overview.last_equality_body_statement_audit.id
            },
        )
