"""
Views for audits app (called tests by users)
"""

from typing import Any

from django.forms.models import ModelForm
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic.edit import UpdateView

from ...common.views import NextPlatformPageMixin
from ...simplified.models import SimplifiedCase
from ...simplified.utils import (
    record_simplified_model_create_event,
    record_simplified_model_update_event,
)
from ..models import StatementAudit, WcagAudit
from ..utils import (
    build_equality_body_retest_context_data,
    create_statement_audit_and_check_results,
    create_wcag_check_result_retests_for_wcag_audit,
)
from .base import StatementAuditUpdateView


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
        reverse("audits:retest-metadata-update", kwargs={"pk": wcag_audit.id})
    )


class EqualityBodyRetestWcagAuditUpdateView(NextPlatformPageMixin, UpdateView):

    model: type[WcagAudit] = WcagAudit
    context_object_name: str = "wcag_audit"

    def get_context_data(self, **kwargs: dict[str, Any]) -> dict[str, Any]:
        """Populate context data for template rendering"""
        context: dict[str, Any] = super().get_context_data(**kwargs)
        wcag_audit: WcagAudit = self.object
        context.update(build_equality_body_retest_context_data(wcag_audit=wcag_audit))
        return context

    def form_valid(self, form: ModelForm) -> HttpResponseRedirect:
        """Add record event on change"""
        if form.changed_data:
            self.object: WcagAudit = form.save(commit=False)
            record_simplified_model_update_event(
                user=self.request.user,
                model_object=self.object,
                simplified_case=self.object.simplified_case,
            )
        return super().form_valid(form)


class EqualityBodyRetestStatementAuditUpdateView(StatementAuditUpdateView):

    def get_context_data(self, **kwargs: dict[str, Any]) -> dict[str, Any]:
        """Populate context data for template rendering"""
        context: dict[str, Any] = super().get_context_data(**kwargs)
        statement_audit: StatementAudit = self.object
        context.update(
            build_equality_body_retest_context_data(statement_audit=statement_audit)
        )
        return context
