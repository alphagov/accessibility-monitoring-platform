"""Views for equality body-requested testing"""

from typing import Any

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse

from ...common.sitemap import PlatformPage, get_platform_page_by_url_name
from ...simplified.models import SimplifiedCase
from ...simplified.utils import (
    record_simplified_model_create_event,
    record_simplified_model_update_event,
)
from ..forms import (
    EqualityBodyDisproportionateBurdenUpdateForm,
    StatementCheckResultRetestFormset,
    WcagAuditRetestMetadataUpdateForm,
    WcagAuditRetestPagesUpdateForm,
)
from ..models import (
    CustomStatementCheckResult,
    StatementAudit,
    StatementPage,
    WcagAudit,
    WcagPageRetest,
)
from ..utils import (
    create_statement_audit_and_check_results,
    create_wcag_check_result_retests_for_wcag_audit,
    get_next_platform_page_equality_body,
)
from .base import AddStatementLinkUpdateView, DeleteStatementPageUpdateView
from .twelve_week import (
    NextTwelveWeekStatementAuditUpdateView,
    NextTwelveWeekWcagAuditUpdateView,
    TwelveWeekDisproportionateBurdenUpdateView,
    TwelveWeekRetestCustomStatementIssueConfirmDeleteTemplateView,
    TwelveWeekRetestCustomStatementIssueCreateView,
    TwelveWeekRetestCustomStatementIssueListFormView,
    TwelveWeekRetestCustomStatementIssueUpdateView,
    TwelveWeekStatementAuditOverviewUpdateView,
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


class EqualityBodyAddStatementPageUpdateView(AddStatementLinkUpdateView):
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


class EqualityBodyStatementAuditOverviewUpdateView(
    TwelveWeekStatementAuditOverviewUpdateView
):

    def get_next_platform_page(self) -> PlatformPage:
        statement_audit: StatementAudit = self.object
        if statement_audit.all_overview_statement_checks_have_passed:
            return get_platform_page_by_url_name(
                url_name="audits:edit-equality-body-retest-statement-website",
                instance=statement_audit,
            )
        return get_platform_page_by_url_name(
            url_name="audits:edit-equality-body-retest-statement-custom",
            instance=statement_audit,
        )

    def get_context_data(self, **kwargs: dict[str, Any]) -> dict[str, Any]:
        context: dict[str, Any] = super().get_context_data(**kwargs)
        statement_check_results_formset: StatementCheckResultRetestFormset = context[
            "statement_check_results_formset"
        ]
        for form in statement_check_results_formset.forms:
            form.fields["public_comment"].label = "12-week email comment"

        statement_audit: StatementAudit = self.object
        context["next_platform_pages"] = [
            get_platform_page_by_url_name(
                url_name="audits:edit-equality-body-retest-statement-website",
                instance=statement_audit,
            ),
            get_platform_page_by_url_name(
                url_name="audits:edit-equality-body-retest-statement-custom",
                instance=statement_audit,
            ),
        ]
        return context


class EqualityBodyRetestCustomStatementIssueFormView(
    TwelveWeekRetestCustomStatementIssueListFormView
):
    template_name: str = (
        "audits/statement_checks/custom_statement_issue_equality_body_list.html"
    )


class EqualityBodyRetestCustomStatementIssueUpdateView(
    TwelveWeekRetestCustomStatementIssueUpdateView
):
    template_name: str = (
        "audits/statement_checks/custom_statement_issue_equality_body_update.html"
    )

    def get_success_url(self) -> str:
        """Return to the list of custom issues"""
        custom_issue: CustomStatementCheckResult = self.object
        url: str = reverse(
            "audits:edit-equality-body-retest-statement-custom",
            kwargs={
                "pk": custom_issue.simplified_case.audit_overview.last_equality_body_statement_audit.id
            },
        )
        return f"{url}#{custom_issue.issue_identifier}"


class EqualityBodyRetestCustomStatementIssueCreateView(
    TwelveWeekRetestCustomStatementIssueCreateView
):
    template_name: str = "audits/forms/custom_statement_issue_equality_body_create.html"

    def get_success_url(self) -> str:
        """Return to the list of custom issues"""
        custom_issue: CustomStatementCheckResult = self.object
        record_simplified_model_create_event(
            user=self.request.user,
            model_object=custom_issue,
            simplified_case=custom_issue.simplified_case,
        )
        url: str = reverse(
            "audits:edit-equality-body-retest-statement-custom",
            kwargs={
                "pk": custom_issue.simplified_case.audit_overview.last_equality_body_statement_audit.id
            },
        )
        return f"{url}#{custom_issue.issue_identifier}"


class EqualityBodyRetestCustomStatementIssueConfirmDeleteTemplateView(
    TwelveWeekRetestCustomStatementIssueConfirmDeleteTemplateView
):
    template_name: str = (
        "audits/statement_checks/custom_statement_issue_equality_body_confirm_delete.html"
    )


def custom_statement_issue_delete_equality_body(
    request: HttpRequest, pk: int
) -> HttpResponse:
    if request.method == "POST":
        custom_issue: CustomStatementCheckResult = get_object_or_404(
            CustomStatementCheckResult, id=pk
        )
        custom_issue.is_deleted = True
        record_simplified_model_update_event(
            user=request.user,
            model_object=custom_issue,
            simplified_case=custom_issue.statement_audit.simplified_case,
        )
        custom_issue.save()
    return redirect(
        reverse(
            "audits:edit-equality-body-retest-statement-custom",
            kwargs={"pk": custom_issue.statement_audit.id},
        )
    )


class EqualityBodyDisproportionateBurdenUpdateView(
    TwelveWeekDisproportionateBurdenUpdateView
):

    form_class: type[EqualityBodyDisproportionateBurdenUpdateForm] = (
        EqualityBodyDisproportionateBurdenUpdateForm
    )


class NextEqualityBodyStatementAuditUpdateView(NextTwelveWeekStatementAuditUpdateView):

    template_name: str = "audits/forms/next_equality_body_statement_audit.html"
    audit_round_type: WcagAudit.AuditRoundType = WcagAudit.AuditRoundType.EQUALITY_BODY

    def get_success_url(self) -> str:
        return reverse(
            "audits:edit-equality-body-retest-statement-pages",
            kwargs={"pk": self.new_retest_statement_audit.id},
        )
