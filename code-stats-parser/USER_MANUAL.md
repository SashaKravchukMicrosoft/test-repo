# How to use this application
## 1. Download and run the application
1. Download the application build from the Repository, get the latest version, and unzip it to your local folder.
2. Run the application `visual-parser.exe`

## 2. Create tokens

### Creating a Personal Access Token (PAT) in Azure DevOps
To create a Personal Access Token (PAT) for Azure DevOps with permissions to access work items, pull requests, commits, and identities:

1. Go to [Azure DevOps](https://msazure.visualstudio.com/_usersSettings/tokens).
2. Click `Settings` next to your profile picture.
3. Click `+ {Personal Access Tokens}`.
4. Enter a name, and set an expiration.
5. Under `Scopes`, select:
   - `Work Items (Read)`
   - `Code (Read)` for pull requests and commits
   - `Identity (Read)`
6. Click `Create` and copy your PAT. Store it securely.

### Creating a Personal Access Token (PAT) in GitHub

To create a Personal Access Token (PAT) for GitHub with permissions to access repositories:

1. Go to [GitHub Settings - Developer settings - Personal access tokens](https://github.com/settings/tokens).
2. Click `Generate new token`.
3. Enter a name and set an expiration date.
4. Under `Select scopes`, choose:
   - `repo` (for full control of private repositories)
   - `read:user` (to read user profile data)
5. Click `Generate token` and copy your PAT. Store it securely.

## 3. Collecting Data for the team:
First of all, notice that application works on team basis. It means that you should have access to all repositories of the team you want to collect data for.
### Prerequisites:
1. Ensure you have access to the Azure DevOps organization and repositories you want to analyze.
2. Ensure you have a local clone of the git repositories you want to analyze.
3. Ensure you have created a Personal Access Token (PAT) with the required permissions as described
4. Ensure you have the aliases of the developers in the team you want to analyze.

### 1. Select the Team Name
1. In the `Team Name` dropdown, select the team you want to collect data for.

### 2. Configure the Repositories
In `Repositories` section, for each line set:
   - `Link to Repo`: Your Azure DevOps repository URL.
   - `Local Path`: Path to your local git repository.
   - `Token`: Your Personal Access Token (PAT) for the repo. To ensure correct rights, check the PAT creation instructions above.
Maximum 15 repositories can be added for now. We might make this number configurable in future releases.

### 3. Add aliases
In the `Aliases` section, add the aliases of the developers in the team you want to analyze, one per line.
Example:
```
[REPOSITORY_ALIAS]|[LOCAL_REPO_EMAIL]->[akvelon.account@akvelon.com]
```
REPOSITORY_ALIAS is the alias of the developer in the repository. For Azure DevOps, it is usually the part before the "@" in the email address. For GitHub, it is the username of the developer.
LOCAL_REPO_EMAIL can be omitted if the REPOSITORY_ALIAS is the same as the email.

Example for Azure DevOps:
```
v-johndoe@microsoft.com->john.doe@akvelon.com
```

Example for GitHub:
```
johndoe|john.doe@gmail.com->john.doe@akvelon.com
```

For GitHub the `REPOSITORY_ALIAS` is needed for making requests to GitHub API, and `LOCAL_REPO_EMAIL` is needed for matching commits in the local git repository.

### 4. Configure the date range
Set the `Date Range` for statistics generation. You can choose from predefined ranges like `Last Quarter`, `Current Quarter`. We might add custom date range selection in future releases.

### 5. Save the configuration
1. After configuring the repositories, aliases, and date range, you can save your configuration for future use.
2. Click `Save Config` to save your configurations.
3. Specify the file name and location to save the configuration file.

### 6. Collect the data
1. Click `Collect Data` to fetch data from the configured repositories.
2. The application will process the data and generate statistics.
3. Once the data collection is complete, you will see a save json file dialog.
4. Save the generated statistics as a JSON file and send it for storing.

### Importing, Exporting, and Saving Configurations
- **Save Config**: Save your current configuration to a default file. It will load on next application start.
- **Export Config**: Export your current configuration to a specified file. You can load this file later.
- **Import Config**: Import a configuration from a specified file. This will overwrite your current settings.