# Build for Windows:
# pyinstaller --onefile visual-parser.py
# Build for Mac:
# pyinstaller --onefile --windowed visual-parser.py
# To pack it up:
# Make a zip file with the executable, USER_MANUAL.md, LICENSE.txt, default.config

import fnmatch
import json
import os
import subprocess
import tkinter as tk
import uuid
from abc import ABC, abstractmethod
from calendar import monthrange
from datetime import datetime
from enum import Enum
from mistune import create_markdown
from tkcalendar import DateEntry
from tkhtmlview import HTMLLabel
from tkinter import ttk, messagebox, filedialog
from typing import List, Dict, Optional, TypedDict
import requests

SCRIPT_VERSION = "1.0"
REPOSITORIES_COUNT = 15
DEFAULT_CONFIG_PATH = "default.config"

class FileCategory(Enum):
    Component = 1
    ServiceLogic = 2
    Test = 3
    ScriptTooling = 4
    Configuration = 5
    StylesAssets = 6
    Documentation = 7
    DatabaseSQL = 8
    TypesInterfaces = 9
    BuildOutput = 10
    PipelineDevOps = 11
    Localization = 12
    TestFixturesMocks = 13
    Uncategorized = 14
    LibraryVendor = 15
    Renamed=16


class GitPushRef(TypedDict, total=False):
    date: str
    pushId: int
    url: str


class GitCommitRef(TypedDict, total=False):
    commitId: str
    author: Dict[str, str]
    committer: Dict[str, str]
    comment: str
    commentTruncated: bool
    changeCounts: Dict[str, int]
    url: str
    remoteUrl: str
    parents: List[str]
    push: GitPushRef
    treeId: str
    _links: Dict[str, any]


class WorkItemType(Enum):
    Feature = 'Feature'
    Bug = 'Bug'


class LoCStats(TypedDict, total=False):
    deleted: int
    added: int
    total: int


class ChangeType(Enum):
    Added = 'Added'
    Edited = 'Edited'
    Deleted = 'Deleted'
    Renamed = 'Renamed'


class FilesStats(TypedDict, total=False):
    renamed: int
    deleted: int
    added: int
    edited: int
    total: int


class ChangedFile(TypedDict, total=False):
    path: str
    category: FileCategory
    locStats: LoCStats
    change_type: ChangeType


class Commit(TypedDict, total=False):
    timestamp: str
    hash: str
    changedFiles: List[ChangedFile]  # Define ChangedFile type if available
    filesStats: FilesStats


class PullRequest(TypedDict, total=False):
    timestamp: str
    title: str
    number: str
    link: str


class WorkItem(TypedDict):
    timestamp: str
    id: str
    internal_id: str
    title: str
    type: WorkItemType
    link: str


class UserMetrics(TypedDict, total=False):
    completedPRs: List[PullRequest]
    completedWorkItems: List[WorkItem]
    commits: List[Commit]


class CodeMetrics:
    def __init__(self, users: Optional[Dict[str, UserMetrics]] = None):
        self.users = users if users is not None else {}

    def add_user(self, name: str, data: UserMetrics):
        if name in self.users:
            existing = self.users[name]
            for key, value in data.items():
                if key in existing and isinstance(existing[key], list) and isinstance(value, list):
                    existing[key].extend(value)
                else:
                    existing[key] = value
        else:
            self.users[name] = data

    def export_json(self) -> None:
        def serializer(obj):
            if isinstance(obj, Enum):
                return obj.value
            return obj.__dict__ if hasattr(obj, '__dict__') else str(obj)

        current_configs = make_config()
        date_from = current_configs["collector-config"]["dateFrom"]
        date_to = current_configs["collector-config"]["dateTo"]
        repositories = [
            {**repo, "token": "****" if repo.get("token") else ""}
            for repo in current_configs["collector-config"]["repositories"]
        ]
        users = current_configs["collector-config"]["aliases"]

        # Ask user where to save the JSON file
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json")],
            initialfile=f"{team_name_var.get() or 'team'}_from_{from_entry.get()}_to_{to_entry.get()}.json",
            title="Save Code Metrics As"
        )
        if file_path:
            with open(file_path, "w") as f:
                json.dump({
                    "scriptVersion": SCRIPT_VERSION,
                    "generatedAt": datetime.now().isoformat(),
                    "configUsed": {
                        "users": users,
                        "dateFrom": date_from,
                        "dateTo": date_to,
                        "repositories": repositories,
                        "apiVersion": "7.1",
                        "teamName": current_configs["collector-config"].get("teamName", "")
                    },
                    "users": self.users,
                }, f, default=lambda o: o.value if isinstance(o, Enum) else str(o), indent=4)
            messagebox.showinfo("Export Complete", f"Code metrics exported to {file_path}")


class LoCClassifier:
    def __init__(self):
            self.mapping = {
            "*.ts": 1,
            "*.tsx": 1,
            "*.jsx": 1,
            "*.vue": 1,
            "*.component.cs": 1,
            "*.cs": 2,
            "*.controller.cs": 2,
            "*.service.cs": 2,
            "*.cpp": 2,
            "*.c": 2,
            "*.h": 9,
            "*.hpp": 9,
            "*.spec.ts": 3,
            "*.test.ts": 3,
            "*.spec.js": 3,
            "*.test.js": 3,
            "test_*.py": 3,
            "*_test.py": 3,
            "*.sh": 4,
            "*.bat": 4,
            "*.ps1": 4,
            "Makefile": 4,
            "*.json": 5,
            "*.yaml": 5,
            "*.yml": 5,
            "*.env": 5,
            "*.css": 6,
            "*.scss": 6,
            "*.less": 6,
            "*.png": 6,
            "*.jpg": 6,
            "*.svg": 6,
            "*.ico": 6,
            "README.md": 7,
            "*.md": 7,
            "*.sql": 8,
            "*.db": 8,
            "*.sqlite": 8,
            "*.proto": 9,
            "*.d.ts": 9,
            "*.bundle.js": 10,
            "*.min.js": 10,
            "*.exe": 10,
            "*.dll": 10,
            "node_modules/*": 15,
            "vendor/*": 15,
            "*.po": 12,
            "*.mo": 12,
            "*.fixture.js": 13,
            "*.mock.js": 13,
            "*_mock.py": 13,
            "*.xml": 5,
            "*.py": 2,
            "*.config": 5,
        }

    def get_category_id(self, file_path: str) -> int:
        # Check for git rename pattern: {old_name=>new_name}
        if "{" in file_path and "=>" in file_path and "}" in file_path:
            return FileCategory.Renamed.value if hasattr(FileCategory, "Renamed") else FileCategory.Uncategorized.value
        for pattern, category_id in self.mapping.items():
            if fnmatch.fnmatch(file_path, pattern):
                return category_id
        return FileCategory.Uncategorized.value

    def convert_commits_list_to_loc_by_category(self, commits: List[Commit]) -> Dict[int, LoCStats]:
        loc_by_category: Dict[int, LoCStats] = {}

        for commit in commits:
            for file_path, stats in commit["files"].items():
                category_id = self.get_category_id(file_path)
                if category_id not in loc_by_category:
                    loc_by_category[category_id] = {"added": 0, "deleted": 0, "total": 0}
                loc_by_category[category_id]["added"] += stats.get("added", 0)
                loc_by_category[category_id]["deleted"] += stats.get("deleted", 0)
                loc_by_category[category_id]["total"] += stats.get("total", 0)
        return loc_by_category


class RepositoryType(Enum):
    ADO = "ADO"
    GH = "GH"


class ACollector(ABC):
    @abstractmethod
    def get_completed_prs_by_creator_id(self) -> List[PullRequest]:
        pass

    @abstractmethod
    def get_git_log_commits_by_email(self) -> List[Commit]:
        pass

    @abstractmethod
    def get_work_items(self) -> List[WorkItem]:
        pass


class ADODataCollector(ACollector):
    def __init__(
            self,
            token: str,
            user_email: str,
            date_from: str,
            date_to: str,
            organization_name: str,
            project_name: str,
            repository_name: str,
            path_to_local_repo: str
    ):
        self.token = token
        self.user_email = user_email
        self.date_from = date_from
        self.date_to = date_to
        self.repository_name = repository_name
        self.organization_name = organization_name
        self.project_name = project_name
        self.repository_name = repository_name
        self.api_domain = f"https://dev.azure.com/"
        self.api_project_url = f"{self.api_domain}{self.organization_name}/{self.project_name}"
        self.wiql_url = f"{self.api_project_url}/_apis/wit/wiql?api-version=7.1-preview.2"
        self.batch_url = f"{self.api_project_url}/_apis/wit/workitemsbatch?api-version=7.1"
        self.path_to_local_repo = path_to_local_repo
        self.identities_url = "https://vssps.dev.azure.com/msazure/_apis/identities"

    # Public Methods
    def get_completed_prs_by_creator_id(self) -> List[PullRequest]:
        completed_prs: List[PullRequest] = []
        creator_id = self._get_creator_id_by_email(self.user_email)

        if not creator_id:
            print(f"Cannot fetch PRs: No creator ID found for email {self.user_email}")
            return completed_prs

        try:
            prs_url = f"{self.api_project_url}/_apis/git/pullrequests"
            prs_params = {
                "searchCriteria.status": "all",
                "searchCriteria.creatorId": creator_id,
                "searchCriteria.queryTimeRangeType": "closed",
                "searchCriteria.minTime": f"{self.date_from}T00:00:00.0000000",
                "searchCriteria.maxTime": f"{self.date_to}T23:59:59.9999999",
                "api-version": "7.1"
            }

            response = requests.get(
                prs_url,
                params=prs_params,
                auth=("", self.token)
            )
            print(f"PRs Request URL: {response.url}")
            if response.status_code == 200:
                data = response.json()
                for pr in data.get("value", []):
                    completed_prs.append(PullRequest(
                        timestamp=pr.get("closedDate", ""),
                        title=pr.get("title", ""),
                        number=str(pr.get("pullRequestId", "")),
                        link=pr.get("url", ""),
                    ))
                print(f"Fetched {len(completed_prs)} completed PRs for {self.user_email}")
            else:
                print(f"PRs request failed: {response.status_code} {response.text}")
        except Exception as e:
            print(f"Error fetching completed PRs: {e}")
        return completed_prs

    def get_work_items(self) -> List[WorkItem]:
        raw_work_items: List[any] = []

        previously_done_ids = self._get_previously_done_items()
        period_done_ids = self._get_period_done_items()
        filtered_period_done_ids = [item_id for item_id in period_done_ids if item_id not in previously_done_ids]
        if filtered_period_done_ids:
            batch_query = {
                "ids": filtered_period_done_ids,
                "fields": [
                    "System.Id",
                    "System.Title",
                    "System.State",
                    "System.WorkItemType",
                    "System.AssignedTo",
                    "Microsoft.VSTS.Common.ClosedDate",
                    "System.ChangedDate"
                ]
            }
            try:
                response = requests.post(
                    self.batch_url,
                    json=batch_query,
                    auth=("", self.token)
                )
                if response.status_code == 200:
                    raw_work_items = response.json().get("value", [])
                    print("Work items fetched")
                else:
                    print(f"Batch request failed: {response.status_code}")
            except Exception as e:
                print(f"Batch request Exception: {e}")
        else:
            print("No filtered work items to fetch.")

        return [
            WorkItem(
                id=str(uuid.uuid4()),
                timestamp=item["fields"].get("Microsoft.VSTS.Common.ClosedDate",
                                             item["fields"].get("System.ChangedDate", "")),
                internal_id=item["fields"]["System.Id"],
                title=item["fields"]["System.Title"],
                type=WorkItemType.Bug if item["fields"]["System.WorkItemType"] == "Bug" else WorkItemType.Feature,
                link=item["url"]
            )
            for item in raw_work_items
        ]

    def get_git_log_commits_by_email(self) -> List[Commit]:
        return GitUtils.get_git_log_commits_by_email_static(
            user_email=self.user_email,
            date_from=self.date_from,
            date_to=self.date_to,
            path_to_local_repo=self.path_to_local_repo,
        )

    # Private Methods
    def _get_period_done_items(self) -> List[str]:
        period_done_ids: List[str] = list()

        wiql_period_done_items_query = {
            "query": f"""
                                SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo],
                                [System.WorkItemType], [System.ChangedDate]
                                FROM WorkItems
                                WHERE [System.TeamProject]=@project
                                AND [System.AssignedTo] = '{self.user_email}'
                                AND [System.State] IN ('Done', 'Completed', 'Closed')
                                AND [System.ChangedDate] >= '{self.date_from}'
                                AND [System.ChangedDate] < '{self.date_to}'
                                ORDER BY [System.ChangedDate] ASC
                            """
        }

        try:
            response = requests.post(
                self.wiql_url,
                json=wiql_period_done_items_query,
                auth=("", self.token)
            )
            if response.status_code == 200:
                data = response.json()
                work_items = data.get("workItems", [])
                period_done_ids = [item["id"] for item in work_items]
                print("Period Done IDs:", period_done_ids)
            else:
                print(f"WIQL period request failed: {response.status_code}")
                print(f"Response: {response.text} | Error: {response.reason}")
        except Exception as e:
            print(f"WIQL period Exception: {e}")

        return period_done_ids

    def _get_creator_id_by_email(self, email: str) -> Optional[str]:
        try:
            params = {
                "searchFilter": "General",
                "filterValue": email,
                "queryMembership": "None",
                "api-version": "7.2-preview.1"
            }
            response = requests.get(
                self.identities_url,
                params=params,
                auth=("", self.token)
            )
            if response.status_code == 200:
                data = response.json()
                identities = data.get("value", [])
                if identities:
                    return identities[0].get("id")
                else:
                    print(f"No identity found with email: {email}")
            else:
                print(f"Identities request failed: {response.status_code} {response.text}")
        except Exception as e:
            print(f"Error fetching creator ID for {email}: {e}")
        return None

    def _get_API_commits_by_email(self) -> List[Commit]:
        commits_list: List[Commit] = []

        try:
            # 1. Get the list of commits for the period
            commits_url = f"{self.api_project_url}/_apis/git/repositories/{self.repository_name}/commits"
            commits_params = {
                "fromDate": f"{self.date_from} 00:00:00",
                "toDate": f"{self.date_to} 23:59:59",
                "author": self.user_email,
                "$top": 1000,
                "api-version": "7.1"
            }

            print(f"Fetching commits from {self.date_from} to {self.date_to}")

            response = requests.get(
                commits_url,
                params=commits_params,
                auth=("", self.token)
            )

            print(f"Request URL: {response.url}")

            if response.status_code != 200:
                print(f"Commits request failed: {response.status_code}")
                print(f"Response: {response.text} | Error: {response.reason}")
                return commits_list

            commits_data = response.json()
            raw_commits: List[GitCommitRef] = commits_data.get("value", [])

            print(f"Found {len(raw_commits)} commits")

            # 2. Get detail for each separate commit
            for raw_commit in raw_commits:
                commit_id = raw_commit["commitId"]
                date = raw_commit["committer"]["date"]
                added: int = raw_commit["changeCounts"]["Add"]
                deleted: int = raw_commit["changeCounts"]["Delete"]
                edited: int = raw_commit["changeCounts"]["Edit"]
                total: int = added + deleted + edited

                commit_files_data = GitUtils.get_commit_files_data_by_hash(commit_id, self.path_to_local_repo)

                commit = Commit(
                    timestamp=date,
                    hash=commit_id,
                    changedFiles=commit_files_data,
                    filesStats=FilesStats(
                        added=added,
                        deleted=deleted,
                        edited=edited,
                        total=total
                    )
                )

                commits_list.append(commit)

        except Exception as e:
            print(f"Get commits Exception: {e}")

        print(f"Total commits processed: {len(commits_list)}")
        return commits_list

    def _get_previously_done_items(self) -> List[str]:
        previously_done_ids: List[str] = list()

        wiql_previously_done_items_query = {
            "query": f"""
                        SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo],
                        [System.WorkItemType], [System.ChangedDate]
                        FROM WorkItems
                        WHERE [System.TeamProject]=@project
                        AND [System.AssignedTo] = '{self.user_email}'
                        AND [System.State] IN ('Done', 'Completed', 'Closed')
                        ORDER BY [System.ChangedDate] ASC
                        ASOF '{self.date_from} 00:00:00.0000000'
                    """
        }
        try:
            response = requests.post(
                self.wiql_url,
                json=wiql_previously_done_items_query,
                auth=("", self.token)
            )
            if response.status_code == 200:
                data = response.json()
                work_items = data.get("workItems", [])
                previously_done_ids = [item["id"] for item in work_items]
                print("Previously Done IDs:", previously_done_ids)
            else:
                print(f"WIQL request failed: {response.status_code}")
        except Exception as e:
            print(f"WIQL Exception: {e}")

        return previously_done_ids

    def _get_commit_files_list_by_id(self, commit_id: str) -> List[str]:
        try:
            changes_url = f"{self.api_project_url}/_apis/git/repositories/{self.repository_name}/commits/{commit_id}/changes"
            changes_params = {
                "api-version": "7.1",
                "$top": 100
            }

            changes_response = requests.get(
                changes_url,
                params=changes_params,
                auth=("", self.token)
            )

            if changes_response.status_code != 200:
                print(f"Changes request failed for commit {commit_id[:8]}: {changes_response.status_code}")
                return []

            changes_data = changes_response.json()
            changes = changes_data.get("changes", [])

            # extract the list of files
            files = []

            for change in changes:
                if "item" in change and "path" in change["item"]:
                    item = change["item"]
                    git_object_type = item.get("gitObjectType")
                    if git_object_type == "blob":
                        file_path = item["path"]
                        files.append(file_path)

            print(f"Processed commit {commit_id[:8]} with {len(files)} files")
            return files

        except Exception as commit_e:
            print(f"Error processing commit {commit_id[:8]}: {commit_e}")
            return []


class GitHubDataCollector(ACollector):
    def __init__(
            self,
            token: str,
            user_email: str,
            date_from: str,
            date_to: str,
            owner: str,
            repo_name: str,
            path_to_local_repo: str,
            user_identifier: str,
    ):
        self.token = token
        self.user_email = user_email
        self.user_identifier = user_identifier
        self.date_from = date_from
        self.date_to = date_to
        self.owner = owner
        self.repo_name = repo_name
        self.path_to_local_repo = path_to_local_repo
        self.api_url = f"https://api.github.com/repos/{self.owner}/{self.repo_name}"

    # Public Methods
    def get_completed_prs_by_creator_id(self) -> List[PullRequest]:
        headers = {"Authorization": f"token {self.token}"}
        prs = []
        url = f"https://api.github.com/search/issues"
        query = (
            f"repo:{self.owner}/{self.repo_name} "
            f"type:pr "
            f"author:{self.user_identifier} "
            f"is:closed "
            f"updated:>={self.date_from} "
            f"updated:<={self.date_to}"
        )
        params = {
            "q": query,
            "per_page": 100,
            "sort": "updated",
            "order": "desc",
        }
        response = requests.get(url, headers=headers, params=params)

        print(f"GitHub PRs Request URL: {response.url}")

        if response.status_code == 200:
            data = response.json()
            for pr in data.get("items", []):
                prs.append(PullRequest(
                    timestamp=pr.get("closed_at", ""),
                    title=pr.get("title", ""),
                    number=str(pr.get("number", "")),
                    link=pr.get("html_url", ""),
                ))
        else:
            print(f"Failed to fetch PRs: {response.status_code} {response.text}")

        return prs

    def get_git_log_commits_by_email(self) -> List[Commit]:
        return GitUtils.get_git_log_commits_by_email_static(
            user_email=self.user_email,
            date_from=self.date_from,
            date_to=self.date_to,
            path_to_local_repo=self.path_to_local_repo,
        )

    def get_work_items(self) -> List[WorkItem]:
        headers = {"Authorization": f"token {self.token}"}
        work_items: List[WorkItem] = []
        url = "https://api.github.com/search/issues"
        query = (
            f"repo:{self.owner}/{self.repo_name} "
            f"author:{self.user_identifier} "
            f"closed:>={self.date_from} "
            f"closed:<={self.date_to} "
            f"-is:pr"
        )
        params = {
            "q": query,
            "per_page": 100,
            "sort": "updated",
            "order": "desc",
        }
        response = requests.get(url, headers=headers, params=params)

        print(f"GitHub Issues Request URL: {response.url}")

        if response.status_code == 200:
            data = response.json()
            for item in data.get("items", []):
                # Filter out issues that have the "pull_request" field (auto-created PR issues)
                if "pull_request" in item:
                    continue

                labels = [l["name"].lower() for l in item.get("labels", [])]

                work_items.append(WorkItem(
                    timestamp=item.get("closed_at", "") or item.get("updated_at", ""),
                    id=str(uuid.uuid4()),
                    internal_id=str(item.get("number", "")),
                    title=item.get("title", ""),
                    type=WorkItemType.Bug if "bug" in labels else WorkItemType.Feature,
                    link=item.get("html_url", ""),
                ))
        else:
            print(f"Failed to fetch issues: {response.status_code} {response.text}")
        return work_items


class DataCollector(ACollector):
    def __init__(
            self,
            token: str = "",
            user_email: str = "",
            user_identifier: str = "",
            date_from: str = "",
            date_to: str = "",
            repo_link: str = "",
            path_to_local_repo: str = ""
    ):
        repo_type = GitUtils.get_repo_type_by_repo_link(repo_link)
        if repo_type == RepositoryType.ADO:
            parsed_repository = GitUtils.parse_ADO_repo_link(repo_link)

            organization_name = parsed_repository.get("organization")
            project_name = parsed_repository.get("project")
            repository_name = parsed_repository.get("repository")

            print(
                f"Collecting data for user: {user_email} in repo: {organization_name}/{project_name}/{repository_name}")
            self.collector = ADODataCollector(
                token=token,
                user_email=user_email,
                date_from=date_from,
                date_to=date_to,
                organization_name=organization_name,
                project_name=project_name,
                repository_name=repository_name,
                path_to_local_repo=path_to_local_repo
            )
        elif repo_type == RepositoryType.GH:
            parsed_repository = GitUtils.parse_GH_repo_link(repo_link)

            owner = parsed_repository.get("owner")
            repo_name = parsed_repository.get("repository")

            print(f"Collecting data for user: {user_email} in repo: {owner}/{repo_name}")
            self.collector = GitHubDataCollector(
                token=token,
                user_email=user_email,
                date_from=date_from,
                date_to=date_to,
                owner=owner,
                repo_name=repo_name,
                path_to_local_repo=path_to_local_repo,
                user_identifier=user_identifier
            )
        else:
            raise ValueError(f"Unsupported repository type for link: {repo_link}")

    def get_completed_prs_by_creator_id(self) -> List[PullRequest]:
        return self.collector.get_completed_prs_by_creator_id()

    def get_git_log_commits_by_email(self) -> List[Commit]:
        return self.collector.get_git_log_commits_by_email()

    def get_work_items(self) -> List[WorkItem]:
        return self.collector.get_work_items()

class GitUtils:
    @staticmethod
    def calculate_file_stats_based_on_commit_changed_files(changed_files: List[ChangedFile]) -> FilesStats:
        stats: FilesStats = {
            "renamed": 0,
            "deleted": 0,
            "added": 0,
            "edited": 0,
            "total": 0
        }
        for file in changed_files:
            change_type = file.get("change_type")
            if change_type == ChangeType.Added:
                stats["added"] += 1
            elif change_type == ChangeType.Deleted:
                stats["deleted"] += 1
            elif change_type == ChangeType.Edited:
                stats["edited"] += 1
            elif change_type == ChangeType.Renamed:
                stats["renamed"] += 1
            stats["total"] += 1
        return stats

    @staticmethod
    def convert_change_type_str_to_ChangeType_enum(change_type_str: str) -> ChangeType:
        mapping = {
            'A': ChangeType.Added,
            'M': ChangeType.Edited,
            'D': ChangeType.Deleted,
            'R': ChangeType.Renamed
        }
        return mapping.get(change_type_str, ChangeType.Edited)

    @staticmethod
    def get_commit_files_data_by_hash(commit_hash: str, path_to_local_repo: str) -> List[ChangedFile]:
        try:
            loc_git_cmd = [
                "git", "show",
                commit_hash,  # 9e6619ddf58af611b9def8c3e101007fd683d9f4
                "--pretty=format:%H",
                "--numstat"
            ]
            loc_result = subprocess.run(loc_git_cmd, capture_output=True, text=True, cwd=path_to_local_repo)
            loc_output = loc_result.stdout.strip()

            loc_lines = loc_output.split("\n")

            change_type_git_cmd = [
                "git", "show",
                commit_hash,
                "--pretty=format:%H",
                "--name-status"
            ]

            change_type_result = subprocess.run(change_type_git_cmd, capture_output=True, text=True, cwd=path_to_local_repo)
            change_type_output = change_type_result.stdout.strip()

            change_type_lines = change_type_output.split("\n")[1:]

            files_data: List[ChangedFile] = []

            for idx, line in enumerate(loc_lines[1:]):
                loc_parts = line.strip().split("\t")
                change_type_parts = change_type_lines[idx]
                if len(loc_parts) == 3:
                    added_str, deleted_str, file_path = loc_parts
                    try:
                        added = int(added_str) if added_str != '-' else 0
                        deleted = int(deleted_str) if deleted_str != '-' else 0
                        total = added + deleted
                        file_change_type_str = change_type_parts[0][0] if change_type_parts else 'M'  # Default to 'M' if not found

                        loc_stats: LoCStats = {
                            "added": added,
                            "deleted": deleted,
                            "total": total
                        }

                        category_id = LoCClassifier().get_category_id(file_path)
                        changed_file: ChangedFile = {
                            "path": file_path,
                            "category": FileCategory(category_id),
                            "locStats": loc_stats,
                            "change_type": GitUtils.convert_change_type_str_to_ChangeType_enum(file_change_type_str)
                        }
                        files_data.append(changed_file)
                    except ValueError as ve:
                        print(f"ValueError processing line '{line}': {ve}")
                else:
                    print(f"Unexpected line format: {line}")

            print("Commit successfully processed:", commit_hash)
            return files_data
        except Exception as e:
            print(f"Error getting commit files data for {commit_hash}: {e}")
            return []

    @staticmethod
    def get_git_log_commits_by_email_static(
            user_email: str,
            date_from: str,
            date_to: str,
            path_to_local_repo: str,
    ) -> List[Commit]:
        commits_list: List[Commit] = []

        try:
            git_cmd = [
                "git", "log",
                f'--since={date_from} 00:00:00',
                f'--until={date_to} 23:59:59',
                f'--author={user_email}',
                '--pretty=format:%H|%cI',
                '--no-merges'
            ]
            result = subprocess.run(git_cmd, capture_output=True, text=True, cwd=path_to_local_repo)
            output = result.stdout.strip()

            entries = output.split("\n")  # Split by double newlines to separate commits

            for entry in entries:
                lines = entry.strip().split("\n")
                if not lines:
                    continue

                header = lines[0]
                parts = header.split("|")
                if len(parts) != 2:
                    print(f"Unexpected header format: {header}")
                    continue

                commit_id, date = parts
                commit_files_data = GitUtils.get_commit_files_data_by_hash(commit_id, path_to_local_repo)
                commit = Commit(
                    timestamp=date,
                    hash=commit_id,
                    changedFiles=commit_files_data,
                    filesStats=GitUtils.calculate_file_stats_based_on_commit_changed_files(commit_files_data)
                )
                commits_list.append(commit)
        except Exception as e:
            print(f"Get git log commits Exception: {e}")
        print(f"Total commits processed: {len(commits_list)}")
        return commits_list

    @staticmethod
    def parse_ADO_repo_link(link: str) -> Optional[Dict[str, str]]:
        try:
            if link.endswith("/"):
                link = link[:-1]
            parts = link.split("/")
            organization = parts[3]
            project = parts[4]
            repository = parts[6]
            return {
                "organization": organization,
                "project": project,
                "repository": repository
            }
        except Exception as e:
            print(f"Error parsing repo link '{link}': {e}")
            return None

    @staticmethod
    def parse_GH_repo_link(link: str) -> Optional[Dict[str, str]]:
        try:
            if link.endswith("/"):
                link = link[:-1]
            parts = link.split("/")
            owner = parts[3]
            repository = parts[4]
            return {
                "owner": owner,
                "repository": repository
            }
        except Exception as e:
            print(f"Error parsing repo link '{link}': {e}")
            return None

    @staticmethod
    def get_repo_type_by_repo_link(repo_link: str) -> RepositoryType:
        if "dev.azure.com" in repo_link or "visualstudio.com" in repo_link:
            return RepositoryType.ADO
        elif "github.com" in repo_link:
            return RepositoryType.GH
        else:
            raise ValueError(f"Unsupported repository link: {repo_link}")


# Create main window
root = tk.Tk()
root.title("ACDC — Akvelon Code Data Collector, v1.0")
root.state('zoomed')
# Notebook (Tabs)
notebook = ttk.Notebook(root)
notebook.pack(fill=tk.BOTH, expand=True)

# --- Data Collection ---
azure_frame = ttk.Frame(notebook)
notebook.add(azure_frame, text="Data Collection")


# Team Name Dropdown
tk.Label(azure_frame, text="1. Team Name:").pack()
team_name_var = tk.StringVar()
team_name_options = [
    ("BDC", [
        "Azure Infra Buildout. New Cloud Buildout",
        "Azure Infra Buildout. OneDCMT + Configuration Optimization",
        "Azure Infra Buildout. SDN BuildOps",
        "Azure Infra Buildout. VSExtension",
        "Azure Infra Buildout. Automate",
        "Azure Infra Buildout. Expansion Tools",
        "Azure Infra Buildout. CIS Configuration Optimization",
        "Azure Infra Buildout. Technical Writers",
        "Intapp.Conflicts",
        "Intapp.Terms",
        "Intapp.Intake",
        "Intapp.General",
        "Intapp.Catalyst",
        "Intapp.Walls",
        "Intapp.BYOBI",
        "Intapp.Signals",
        "Intapp.Reporting",
        "Intapp EC",
        "Intapp.Risk Ops",
        "AppCenter Analytics/Diagnostics",
        "AppCenter Core/Distribution",
        "AzDO Boards",
        "AzDO Repos",
        "AzDO Pipelines",
        "GitHub Actions"
    ]),
    ("CCV", [
        "MS CSCP (Main)",
        "MS Azure Specialized",
        "MSFT LCS",
        "Solius",
        "AMN Healthcare",
        "Google GKE AI",
        "Google Apache Beam",
        "MS Defender",
        "MS AX COPS DRI project",
        "MS Commerce Compliance",
        "MS CMT",
        "MS ILDC BAG Team",
        "Bloomberg Tax - Team Extension",
        "Microsoft AX Retail Sales Copilot",
        "MS Quantum",
        "Dropbox Engineering"
    ])
]

team_name_menu = tk.Menubutton(azure_frame, textvariable=team_name_var, relief=tk.RAISED, width=50)
team_name_menu.menu = tk.Menu(team_name_menu, tearoff=0)
team_name_menu["menu"] = team_name_menu.menu

def set_team_name(value):
    team_name_var.set(value)

for group, teams in team_name_options:
    team_name_menu.menu.add_command(label=group, state="disabled", font=("TkDefaultFont", 10, "bold"))
    for team in teams:
        team_name_menu.menu.add_command(
            label="   " + team,  # Indent
            command=lambda t=team: set_team_name(t)
        )

team_name_menu.pack(fill=tk.X, padx=10, pady=5)

class RepositoriesConfig:
    def __init__(self, parent):
        self.entries = []
        self.frame = ttk.LabelFrame(parent, text="2. Repositories", borderwidth=2, relief="groove")
        self.frame.pack(fill=tk.X, padx=10, pady=10)

        # Add column labels using grid for alignment
        label_frame = tk.Frame(self.frame)
        label_frame.pack(fill=tk.X, padx=2, pady=1)
        tk.Label(label_frame, text="Link to repo", width=45, anchor="w").grid(row=0, column=0, padx=2, sticky="w")
        tk.Label(label_frame, text="Local Path", width=25, anchor="w").grid(row=0, column=1, padx=2, sticky="w")
        tk.Label(label_frame, text="Token", width=45, anchor="w").grid(row=0, column=2, padx=2, sticky="w")
        tk.Label(label_frame, text="", width=3).grid(row=0, column=3, padx=2)
        tk.Label(label_frame, text="", width=6).grid(row=0, column=4, padx=2)

        for i in range(REPOSITORIES_COUNT):
            row = []
            row_frame = tk.Frame(self.frame)
            row_frame.pack(fill=tk.X, padx=2, pady=1)
            link_entry = tk.Entry(row_frame, width=45)
            link_entry.grid(row=0, column=0, padx=2, sticky="w")
            path_var = tk.StringVar()
            def browse_path(var=path_var):
                path = tk.filedialog.askdirectory()
                if path:
                    var.set(path)
            path_entry = tk.Entry(row_frame, textvariable=path_var, width=25)
            path_entry.grid(row=0, column=1, padx=2, sticky="w")
            token_entry = tk.Entry(row_frame, width=45)
            token_entry.grid(row=0, column=3, padx=2, sticky="w")
            browse_btn = tk.Button(row_frame, text="...", width=3, command=lambda v=path_var: browse_path(v))
            browse_btn.grid(row=0, column=2, padx=2)
            clear_btn = tk.Button(row_frame, text="Clear", width=6, command=lambda e=[link_entry, path_var, token_entry]: [x.delete(0, tk.END) if isinstance(x, tk.Entry) else x.set("") for x in e])
            clear_btn.grid(row=0, column=4, padx=2)
            row.extend([link_entry, path_var, token_entry])
            self.entries.append(row)

    def export(self):
        result = []
        for link_entry, path_var, token_entry in self.entries:
            link = link_entry.get().strip()
            if link:
                result.append({
                    "repo_link": link,
                    "repo_path": path_var.get().strip(),
                    "token": token_entry.get().strip()
                })
        return result

    def import_config(self, config_list):
        for i, item in enumerate(config_list):
            if i < len(self.entries):
                link_entry, path_var, token_entry = self.entries[i]
                link_entry.delete(0, tk.END)
                link_entry.insert(0, item.get("repo_link", ""))
                path_var.set(item.get("repo_path", ""))
                token_entry.delete(0, tk.END)
                token_entry.insert(0, item.get("token", ""))

# Add RepositoriesConfig above Tokens Textarea
repositories_config = RepositoriesConfig(azure_frame)

# Aliases Textarea
tk.Label(azure_frame, text="3. Aliases (Emails):").pack()
alias_text = tk.Text(azure_frame, height=5)
alias_text.pack(fill=tk.X, padx=10, pady=5)


# Quarter buttons
def set_last_quarter():
    today = datetime.today()
    current_quarter = (today.month - 1) // 3 + 1
    if current_quarter == 1:
        year = today.year - 1
        quarter = 4
    else:
        year = today.year
        quarter = current_quarter - 1
    date_from = datetime(year, 3 * (quarter - 1) + 1, 1)
    last_day = monthrange(year, 3 * quarter)[1]
    date_to = datetime(year, 3 * quarter, last_day)
    from_entry.set_date(date_from.strftime("%Y-%m-%d"))
    to_entry.set_date(date_to.strftime("%Y-%m-%d"))

def set_current_quarter():
    today = datetime.today()
    quarter = (today.month - 1) // 3 + 1
    date_from = datetime(today.year, 3 * (quarter - 1) + 1, 1)
    last_month = 3 * quarter
    last_day = monthrange(today.year, last_month)[1]
    date_to = datetime(today.year, last_month, last_day)
    from_entry.set_date(date_from.strftime("%Y-%m-%d"))
    to_entry.set_date(date_to.strftime("%Y-%m-%d"))

# Date fields in a labeled frame
date_frame = ttk.LabelFrame(azure_frame, text="4. Date Range", borderwidth=2, relief="groove")
date_frame.pack(fill=tk.X, padx=10, pady=10)

quarter_buttons_frame = tk.Frame(date_frame)
quarter_buttons_frame.pack(pady=2)
last_quarter_btn = tk.Button(quarter_buttons_frame, text="Set Date Range to Last Quarter", command=set_last_quarter)
last_quarter_btn.pack(side=tk.LEFT, padx=5)
current_quarter_btn = tk.Button(quarter_buttons_frame, text="Set  Date Range to Current Quarter", command=set_current_quarter)
current_quarter_btn.pack(side=tk.LEFT, padx=5)

date_inputs_frame = tk.Frame(date_frame)
date_inputs_frame.pack(fill=tk.X, padx=10, pady=5)

# From Date column
from_col = tk.Frame(date_inputs_frame, width=1)
from_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
tk.Label(from_col, text="From Date (YYYY-MM-DD):").pack()
from_entry = DateEntry(from_col, date_pattern="yyyy-mm-dd")
from_entry.pack(fill=tk.X, pady=5)

# To Date column
to_col = tk.Frame(date_inputs_frame, width=1)
to_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
tk.Label(to_col, text="To Date (YYYY-MM-DD):").pack()
to_entry = DateEntry(to_col, date_pattern="yyyy-mm-dd")
to_entry.pack(fill=tk.X, pady=5)

# Disable the default behavior that closes on focus out to fix the close bug
from_entry._top_cal.bind("<FocusOut>", lambda e: None)
to_entry._top_cal.bind("<FocusOut>", lambda e: None)

def make_config():
    return {
        "config-version": SCRIPT_VERSION,
        "collector-config": {
            "repositories": repositories_config.export(),
            "aliases": [line.strip() for line in alias_text.get("1.0", tk.END).strip().splitlines() if line.strip()],
            "dateFrom": from_entry.get(),
            "dateTo": to_entry.get(),
            "teamName": team_name_var.get()
        }
    }

def save_config():
    config = make_config()
    file_path = DEFAULT_CONFIG_PATH
    with open(file_path, "w") as f:
        json.dump(config, f, indent=4)
    messagebox.showinfo("Save Config", f"Configuration exported to {file_path}")

def export_config():
    config = make_config()
    file_path = filedialog.asksaveasfilename(
        defaultextension=".config",
        filetypes=[("Config Files", "*.config")],
        initialfile=f"{team_name_var.get() or 'team'}_from_{from_entry.get()}_to_{to_entry.get()}.config",
        title="Save Config As"
    )
    if file_path:
        with open(file_path, "w") as f:
            json.dump(config, f, indent=4)
        messagebox.showinfo("Save Config", f"Configuration exported to {file_path}")

def import_config_dialog():
    file_path = filedialog.askopenfilename(filetypes=[("Config Files", "*.config")])
    import_config(file_path)
    messagebox.showinfo("Import Config", f"Configuration imported from {file_path}")


def import_config(file_path: str):
    if not file_path:
        return
    try:
        with open(file_path, "r") as f:
            config = json.load(f)

        # Version check: config-version must match SCRIPT_VERSION
        if config.get("config-version") != SCRIPT_VERSION:
            messagebox.showerror("Import Config", f"Config version mismatch: expected {SCRIPT_VERSION}, got {config.get('config-version')}")
            return

        collector_config = config.get("collector-config", {})
        repositories_config.import_config(collector_config.get("repositories", []))
        aliases = "\n".join(collector_config.get("aliases", []))
        alias_text.delete("1.0", tk.END)
        alias_text.insert(tk.END, aliases)
        if "dateFrom" in collector_config:
            from_entry.set_date(collector_config["dateFrom"])
        if "dateTo" in collector_config:
            to_entry.set_date(collector_config["dateTo"])
        if "teamName" in collector_config:
            team_name_var.set(collector_config["teamName"])

    except Exception as e:
        messagebox.showerror("Import Config", f"Failed to import config: {e}")

def collect_data():
    current_config = make_config()
    aliases = current_config["collector-config"]["aliases"]
    date_from = current_config["collector-config"]["dateFrom"]
    date_to = current_config["collector-config"]["dateTo"]
    repositories = current_config["collector-config"]["repositories"]

    # Optional: Validate dates
    try:
        from_date = datetime.strptime(date_from, "%Y-%m-%d")
        to_date = datetime.strptime(date_to, "%Y-%m-%d")
    except ValueError:
        messagebox.showerror("Error", "Dates must be in YYYY-MM-DD format")
        return

    if from_date > to_date:
        messagebox.showerror("Error", "'From Date' must be earlier than or equal to 'To Date'")
        return

    # Validate inputs
    if not aliases:
        messagebox.showerror("Error", "At least one alias (email) is required")
        return

    users_list = [alias.split("->")[0].strip() for alias in aliases if "->" in alias]
    akvelon_users_list = [alias.split("->")[1].strip() for alias in aliases if "->" in alias]

    if not users_list:
        messagebox.showerror("Error", "Aliases must be in the format '{ADO-email}->{Akvelon-email}'")
        return

    if not repositories or not repositories[0].get("repo_link"):
        messagebox.showerror("Error", "At least one repository is required")
        return

    if not repositories[0].get("repo_path"):
        messagebox.showerror("Error", "Local path for the repository is required")
        return

    code_metrics = CodeMetrics()

    for idx, user_identifier in enumerate(users_list):
        akvelon_user = akvelon_users_list[idx]
        user_id_chunks = user_identifier.split("|")
        if len(user_id_chunks) == 2:
            user_name = user_id_chunks[0].strip()
            user_email = user_id_chunks[1].strip()
        else:
            user_email = user_identifier
            user_name = None

        if "@" not in akvelon_user:
            messagebox.showerror("Error", f"Invalid Akvelon email format: {akvelon_user}")
            return

        for repository in repositories:
            required_keys = ["repo_link", "repo_path", "token"]
            if not all(repository.get(key) for key in required_keys):
                continue

            data_collector = DataCollector(
                token=repository["token"],
                user_identifier=user_name,
                user_email=user_email,
                date_to=date_to,
                date_from=date_from,
                repo_link=repository["repo_link"],
                path_to_local_repo=repository["repo_path"],
            )

            code_metrics.add_user(akvelon_user, UserMetrics(
                completedPRs=data_collector.get_completed_prs_by_creator_id(),
                completedWorkItems=data_collector.get_work_items(),
                commits=data_collector.get_git_log_commits_by_email(),
            ))

    print(f"Data collection completed for {len(code_metrics.users)} users.")
    messagebox.showinfo("Data Collection", f"Data collection completed for {len(code_metrics.users)} users. Exporting to JSON...")
    code_metrics.export_json()

# Buttons Frame for inline layout
buttons_frame = tk.Frame(azure_frame)
buttons_frame.pack(pady=10)

export_btn = tk.Button(buttons_frame, text="Save Config", command=save_config)
export_btn.pack(side=tk.LEFT, padx=5)

export_btn = tk.Button(buttons_frame, text="Export Config", command=export_config)
export_btn.pack(side=tk.LEFT, padx=5)

import_btn = tk.Button(buttons_frame, text="Import Config", command=import_config_dialog)
import_btn.pack(side=tk.LEFT, padx=5)

collect_button = tk.Button(buttons_frame, text="Collect Data", command=collect_data)
collect_button.pack(side=tk.LEFT, padx=5)

# --- How to use Tab ---
howto_frame = ttk.Frame(notebook)
notebook.add(howto_frame, text="How to use")

with open("./USER_MANUAL.md", "r", encoding="utf-8") as f:
    md_text = f.read()

# Create a frame with white background and fill all available space
howto_content_frame = tk.Frame(howto_frame, bg="white")
howto_content_frame.pack(fill="both", expand=True, padx=10, pady=10)

# Add a vertical scrollbar
scrollbar = tk.Scrollbar(howto_content_frame, orient="vertical")
scrollbar.pack(side="right", fill="y")

# Parse markdown to HTML
html_content = create_markdown(renderer='html')(md_text)
# Create HTMLLabel with white background and attach scrollbar
html_label = HTMLLabel(howto_content_frame, html=html_content, background="white")
html_label.pack(fill="both", expand=True)

# Connect scrollbar to HTMLLabel's underlying Text widget
html_label.config(yscrollcommand=scrollbar.set)
scrollbar.config(command=html_label.yview)

if os.path.exists(DEFAULT_CONFIG_PATH):
    try:
        import_config(DEFAULT_CONFIG_PATH)
    except Exception as e:
        print(f"Failed to auto-import config: {e}")

root.mainloop()