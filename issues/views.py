
import json
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from issues.models import (
    Reporter,
    Issue,
    CriticalIssue,
    LowPriorityIssue,
)


BASE_DIR = Path(settings.BASE_DIR)
REPORTERS_FILE = BASE_DIR / "reporters.json"
ISSUES_FILE = BASE_DIR / "issues.json"


# --------------------------------------------------
# JSON File Helpers
# --------------------------------------------------

def _load_json(filepath):
    """Load JSON data from a file."""

    if not filepath.exists():
        return []

    content = filepath.read_text(encoding="utf-8").strip()

    if not content:
        return []

    try:
        data = json.loads(content)
        return data if isinstance(data, list) else []

    except json.JSONDecodeError:
        return []


def _save_json(filepath, data):
    """Save data to a JSON file."""

    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, default=str)


def _parse_json_body(request):
    """Parse JSON request body."""

    try:
        data = json.loads(request.body.decode("utf-8"))

        if not isinstance(data, dict):
            return None

        return data

    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _method_not_allowed():
    """Return a standard 405 response."""

    return JsonResponse(
        {"error": "Method not allowed"},
        status=405
    )


# --------------------------------------------------
# Issue Factory
# --------------------------------------------------

def _build_issue(data):
    """
    Factory method that creates the appropriate
    Issue subclass based on priority.
    """

    priority = data.get("priority")

    kwargs = {
        "id": data.get("id"),
        "title": data.get("title"),
        "description": data.get("description"),
        "status": data.get("status"),
        "priority": priority,
        "reporter_id": data.get("reporter_id"),
        "created_at": data.get("created_at"),
    }

    if priority == "critical":
        return CriticalIssue(**kwargs)

    if priority == "low":
        return LowPriorityIssue(**kwargs)

    return Issue(**kwargs)


# --------------------------------------------------
# Reporter API
# --------------------------------------------------

@csrf_exempt
def reporters_view(request):

    # CREATE REPORTER
    if request.method == "POST":

        data = _parse_json_body(request)

        if data is None:
            return JsonResponse(
                {"error": "Invalid JSON payload. Expected a JSON object."},
                status=400
            )

        reporter = Reporter(
            id=data.get("id"),
            name=data.get("name"),
            email=data.get("email"),
            team=data.get("team"),
        )

        try:
            reporter.validate()

        except ValueError as exc:
            return JsonResponse(
                {"error": str(exc)},
                status=400
            )

        reporters = _load_json(REPORTERS_FILE)

        # Check duplicate reporter ID
        if any(
            item.get("id") == reporter.id
            for item in reporters
        ):
            return JsonResponse(
                {"error": "Reporter with this ID already exists"},
                status=409
            )

        reporter_data = reporter.to_dict()

        reporters.append(reporter_data)

        _save_json(REPORTERS_FILE, reporters)

        return JsonResponse(
            reporter_data,
            status=201
        )

    # GET REPORTERS
    elif request.method == "GET":

        reporters = _load_json(REPORTERS_FILE)

        reporter_id_param = request.GET.get("id")

        # Fetch individual reporter
        if reporter_id_param is not None:

            try:
                reporter_id = int(reporter_id_param)

            except ValueError:
                return JsonResponse(
                    {"error": "Invalid ID parameter"},
                    status=400
                )

            for item in reporters:

                if item.get("id") == reporter_id:
                    return JsonResponse(item, status=200)

            return JsonResponse(
                {"error": "Reporter not found"},
                status=404
            )

        # Fetch all reporters
        return JsonResponse(
            reporters,
            safe=False,
            status=200
        )

    return _method_not_allowed()


# --------------------------------------------------
# Issue API
# --------------------------------------------------

@csrf_exempt
def issues_view(request):

    # CREATE ISSUE
    if request.method == "POST":

        data = _parse_json_body(request)

        if data is None:
            return JsonResponse(
                {"error": "Invalid JSON payload. Expected a JSON object."},
                status=400
            )

        # Build appropriate issue object
        try:
            issue = _build_issue(data)

            issue.validate()

        except (ValueError, TypeError, AttributeError) as exc:
            return JsonResponse(
                {"error": str(exc)},
                status=400
            )

        # Verify reporter exists
        reporters = _load_json(REPORTERS_FILE)

        reporter_exists = any(
            reporter.get("id") == issue.reporter_id
            for reporter in reporters
        )

        if not reporter_exists:
            return JsonResponse(
                {"error": "Reporter not found"},
                status=404
            )

        issues = _load_json(ISSUES_FILE)

        # Check duplicate issue ID
        if any(
            item.get("id") == issue.id
            for item in issues
        ):
            return JsonResponse(
                {"error": "Issue with this ID already exists"},
                status=409
            )

        # Save issue
        issue_data = issue.to_dict()

        issues.append(issue_data)

        _save_json(ISSUES_FILE, issues)

        # Build response
        response_data = dict(issue_data)

        response_data["message"] = issue.describe()

        return JsonResponse(
            response_data,
            status=201
        )

    # GET ISSUES
    elif request.method == "GET":

        issues = _load_json(ISSUES_FILE)

        issue_id_param = request.GET.get("id")
        status_param = request.GET.get("status")

        # Fetch individual issue
        if issue_id_param is not None:

            try:
                issue_id = int(issue_id_param)

            except ValueError:
                return JsonResponse(
                    {"error": "Invalid ID parameter"},
                    status=400
                )

            for item in issues:

                if item.get("id") == issue_id:
                    return JsonResponse(item, status=200)

            return JsonResponse(
                {"error": "Issue not found"},
                status=404
            )

        # Filter issues by status
        if status_param is not None:

            matching_issues = [
                item
                for item in issues
                if item.get("status") == status_param
            ]

            return JsonResponse(
                matching_issues,
                safe=False,
                status=200
            )

        # Fetch all issues
        return JsonResponse(
            issues,
            safe=False,
            status=200
        )

    return _method_not_allowed()
