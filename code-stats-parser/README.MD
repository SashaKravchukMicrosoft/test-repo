# Code Stats Contract (v1.0.0)

The Data Collector executable is a visual interface built in Python that collects data from ADO and GitHub and exports it in a unified JSON format, as described by the type structure below.

### Types

```typescript
// File categories (LoCByCategory keys)
export enum FileCategory {
  Component = 1,
  ServiceLogic = 2,
  Test = 3,
  ScriptTooling = 4,
  Configuration = 5,
  StylesAssets = 6,
  Documentation = 7,
  DatabaseSQL = 8,
  TypesInterfaces = 9,
  BuildOutput = 10,
  PipelineDevOps = 11,
  Localization = 12,
  TestFixturesMocks = 13,
  Uncategorized = 14,
  LibraryVendor = 15,
}

// Work Item types
export enum WorkItemType {
  Feature = "Feature",
  Bug = "Bug",
}

export interface LoCStats {
  deleted: number;
  added: number;
  total: number;
}

export interface FilesStats {
  deleted: number;
  added: number;
  edited: number;
  total: number;
}

export interface ChangedFile {
  path: string;
  category: FileCategory;
  locStats: LoCStats;
}

export interface Commit {
  timestamp: string; // commit date
  hash: string;
  changedFiles: ChangedFile[];
  filesStats: FilesStats;
}

// Pull Request object
export interface PullRequest {
  timestamp: string;
  title: string;
  number: string;
  link: string;
  commitIds: string[];
}

// Work Item object
export interface WorkItem {
  id: string;
  timestamp: string; // closed date
  internal_id: number; // FIXED: number in JSON
  title: string;
  type: WorkItemType;
  link: string;
}

// LoC grouped by file category
export interface LoCByCategory {
  [categoryId: number]: LoCStats;
}

export interface UserMetrics {
  completedPRs: PullRequest[];
  completedWorkItems: WorkItem[];
  commits: Commit[];
}

interface RepositoryConfig {
  organization: string
  project: string
  repository: string
  repo_path: string
}

interface ADOCollectorConfig {
  users: string[],
  dateFrom: string,
  dateTo: string,
  repositories: RepositoryConfig[],
  apiVersion: string
}

export interface CodeMetrics {
  scriptVersion: string;
  generatedAt: string;
  configUsed: ADOCollectorConfig
  users: {
    [userEmail: string]: UserMetrics;
  };
}
```

### JSON Example

```JSON
{
    "scriptVersion": "1.0.0",
    "generatedAt": "2025-10-01T12:16:47.641247",
    "configUsed": {
        "users": [
            "v-bulats@microsoft.com->bulat.safiullin@akvelon.com"
        ],
        "dateFrom": "2025-09-01",
        "dateTo": "2025-09-30",
        "repositories": [
            {
                "organization": "msazure",
                "project": "One",
                "repository": "MCIO-CPE-StratusApplications",
                "repo_path": "C:/projects/ai-metrics/ai-efficiency-metrics"
            }
        ],
        "apiVersion": "7.1"
    },
    "users": {
        "developer.developer@akvelon.com": {
            "completedPRs": [
                {
                    "timestamp": "2025-09-30T17:06:33.424607Z",
                    "title": "CSCP: send message to agent without chat being triggered",
                    "number": "13607954",
                    "link": "https://dev.azure.com/msazure/b32aa71e-8ed2-41b2-9d77-5bc261222004/_apis/git/repositories/ea1356e5-2546-4c46-8b21-56c4e621839f/pullRequests/13607954",
                    "commitIds": []
                }
            ],
            "completedWorkItems": [
                {
                    "id": "59ec53c8-c82d-48ec-93ac-54f74b718366",
                    "timestamp": "2025-09-25T13:21:21.76Z",
                    "internal_id": 35129429,
                    "title": "Change Wiki page for Buttons AI-Canvas message types",
                    "type": "Feature",
                    "link": "https://dev.azure.com/msazure/_apis/wit/workItems/35129429"
                }
            ],
            "commits": [
                {
                    "timestamp": "2025-09-30T15:43:18Z",
                    "hash": "1fea1ac50f016be23b5edcf0547f40a2e1a13a18",
                    "changedFiles": [
                        {
                            "path": "src/applications/stratus-ai-widget-react/package.json",
                            "category": 5,
                            "locStats": {
                                "added": 1,
                                "deleted": 1,
                                "total": 2
                            }
                        }
                    ],
                    "filesStats": {
                        "added": 0,
                        "deleted": 0,
                        "edited": 2,
                        "total": 2
                    }
                }
            ]
        }
    }
}

```

### File categories and mapping

```json
{
  "categories": {
    "1": "Component",
    "2": "Service / Logic",
    "3": "Test",
    "4": "Script / Tooling",
    "5": "Configuration",
    "6": "Styles / Assets",
    "7": "Documentation",
    "8": "Database / SQL",
    "9": "Types / Interfaces",
    "10": "Build / Output",
    "11": "Pipeline / DevOps",
    "12": "Localization / i18n",
    "13": "Tests Fixtures / Mocks",
    "14": "Uncategorized",
    "15": "Library / Vendor"
  },
  "mapping": {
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
    "*.xml": 5
  }
}
```

## 🚀 Setup Steps

Follow these steps to set up the **Developer Productivity Metrics** stack:

---

### **Step 1. Apply Elasticsearch Index Template**

Create the index template in Elasticsearch:

```bash
curl -X PUT "http://localhost:9200/_index_template/code-metrics-v1" \
     -H 'Content-Type: application/json' \
     -d @elastic/code-metrics-v1-template.json
```

Create the index immediately:

```bash
curl -X PUT "http://localhost:9200/code-metrics-v1" \
```

### **Step 2. Load Data into Elasticsearch**

Use the ETL script to transform collector JSON into flattened event documents and load them:

`python3 scripts/etl_load_metrics.py --input data/code_metrics.json`

### **Step 3. Import Grafana Dashboard**

`dashboards/code-metrics-dashboard.json`
