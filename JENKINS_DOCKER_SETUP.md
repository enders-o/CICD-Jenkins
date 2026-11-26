# Running the Jenkins lab in Docker

The assignment from `README.md`, run entirely in Docker containers instead of a local Jenkins/Java/Python install.

## What's in the repo

| File | Purpose |
|---|---|
| `docker-compose.yml` | Jenkins controller + Docker-in-Docker sidecar (+ optional webhook relay) on a fixed-IP network |
| `jenkins/Dockerfile` | Jenkins LTS (JDK 21) with Python 3, pytest, git and the Docker CLI added |
| `app.py` | The sample app (`Hello, Jenkins!`) |
| `test_app.py` | pytest tests (bonus) |
| `Dockerfile` | Image for the sample app (bonus: Docker deployment) |
| `Jenkinsfile` | Optional pipeline version of the job (bonus) |

## Containers and IPs

| Container | IP on `jenkins-net` (172.30.0.0/24) | How to reach it |
|---|---|---|
| `jenkins` | **172.30.0.10** | **http://localhost:8080** from your browser |
| `jenkins-docker` (DinD) | **172.30.0.20** | Internal only. Jenkins uses it at `tcp://docker:2376` (TLS) |
| `jenkins-smee` (optional) | **172.30.0.30** | Internal only. Relays GitHub webhooks to Jenkins |

> On Docker Desktop for Windows the `172.30.0.x` addresses exist inside Docker's VM, so your Windows browser can't reach them. Use **localhost:8080** (published port). To reach Jenkins from another device on the same network, use `http://<your-PC-LAN-IP>:8080`. Find your LAN IP with `ipconfig` ("IPv4 Address"), and allow port 8080 through Windows Firewall if needed.

## Start / stop

```powershell
docker compose up -d --build        # start (first build takes a few minutes)
docker compose ps                   # status
docker compose logs -f jenkins      # logs
docker compose stop                 # stop, keeps all Jenkins config
docker compose down -v              # remove everything, including Jenkins data (fresh start)
```

Initial admin password:

```powershell
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

---

## Steps in the Jenkins UI

### 1. Unlock Jenkins
1. Open **http://localhost:8080**.
2. Paste the initial admin password (command above) and click **Continue**.

### 2. Install suggested plugins
Click **Install suggested plugins** and wait for it to finish.

### 3. Create the admin user
Fill in username, password, full name and email, then click **Save and Continue**. Keep the Instance URL as `http://localhost:8080/`, then click **Save and Finish** and **Start using Jenkins**.

### 4. Install plugins
1. Go to **Manage Jenkins > Plugins > Available plugins**.
2. Search for **ShiningPanda** and tick it. Git is already installed with the suggested plugins; you can confirm under **Installed plugins**.
3. Click **Install**. Tick **Restart Jenkins when installation is complete and no jobs are running**, then log back in.

### 5. Configure Python
1. Go to **Manage Jenkins > Tools**, scroll to **Python installations**, and click **Add Python**.
2. Set **Name** to `Python3` and **Home or executable** to `/usr`. Python 3 is already installed in the container at `/usr/bin/python3`, so don't tick "Install automatically".
3. Click **Save**.

### 6. Create a GitHub Personal Access Token
1. On GitHub, go to **Settings > Developer settings > Personal access tokens > Tokens (classic) > Generate new token**.
2. Select the `repo` scope. Add `admin:repo_hook` too if you'll do the webhook bonus.
3. Copy the token.

### 7. Create the job
1. Click **+ New Item** on the dashboard.
2. Name it `SamplePythonApp_Build`, select **Freestyle project**, and click **OK**.

### 8. Source Code Management
1. Select **Git**.
2. Set **Repository URL** to `https://github.com/enders-o/CICD-Jenkins.git`.
3. Under **Credentials**, click **Add > Jenkins**:
   - Kind: **Username with password**
   - Username: your GitHub username
   - Password: the PAT from step 6
   - ID: `github-pat`
   - Click **Add**, then select the new credential from the dropdown.
4. Set **Branch Specifier** to `*/main`.

### 9. Build Triggers
- Tick **Poll SCM** and set the schedule to `H/5 * * * *` (checks GitHub every 5 minutes).
- *(Bonus)* Also tick **GitHub hook trigger for GITScm polling** (see the webhook section below).

### 10. Build steps
Jenkins runs on Linux inside the container, so use **Execute shell**, not "Execute Windows batch command".

**Add build step > Execute shell** (the required step):
```sh
python --version
python app.py
```

*(Bonus: tests)* **Add build step > Execute shell**:
```sh
python -m pytest -v --junitxml=test-results.xml
```

*(Bonus: Docker deployment)* **Add build step > Execute shell**:
```sh
docker build -t sample-python-app:$BUILD_NUMBER -t sample-python-app:latest .
docker run --rm --name sample-python-app-$BUILD_NUMBER sample-python-app:$BUILD_NUMBER
```

*(Bonus: test report)* **Post-build Actions > Add post-build action > Publish JUnit test result report**, with **Test report XMLs** set to `test-results.xml`.

### 11. Save and build
1. Click **Save**, then **Build Now**.
2. Open the build (#1) and click **Console Output**. You should see:
   - `Hello, Jenkins!`
   - `2 passed` (bonus tests)
   - `Hello, Jenkins!` again from the Docker container (bonus deployment)
   - `Finished: SUCCESS`
3. The job page will show a **Test Result** trend after a couple of builds. This is what you demo.

---

## Bonus: build automatically on every push (webhook)

GitHub can't reach `localhost`, so a small relay container forwards webhooks from smee.io to Jenkins.

1. Open **https://smee.io/new** in your browser and copy the channel URL (e.g. `https://smee.io/AbC123xyz`).
2. Create a `.env` file in the repo root. It's git-ignored.
   ```
   SMEE_URL=https://smee.io/AbC123xyz
   ```
3. Start the relay:
   ```powershell
   docker compose --profile webhook up -d
   docker compose logs -f smee          # should show "Forwarding https://smee.io/... to http://jenkins:8080/github-webhook/"
   ```
4. On GitHub, go to **repo > Settings > Webhooks > Add webhook**:
   - **Payload URL**: your smee URL
   - **Content type**: `application/json`
   - **Which events**: *Just the push event*
   - Click **Add webhook**.
5. In the job, make sure **GitHub hook trigger for GITScm polling** is ticked (step 9).
6. Push a commit. A build should start within seconds, and its page will say "Started by GitHub push".

## Bonus (optional): Pipeline job from the Jenkinsfile

1. Click **+ New Item**, name it `SamplePythonApp_Pipeline`, select **Pipeline**, and click **OK**.
2. Under **Pipeline**, set **Definition** to **Pipeline script from SCM** and **SCM** to **Git**. Use the same repo URL and credentials, branch `*/main`, and **Script Path** `Jenkinsfile`.
3. Click **Save**, then **Build Now**. You'll see the stages Run app, Test, and Deploy (Docker).

## Docker-specific troubleshooting

| Symptom | Fix |
|---|---|
| `localhost:8080` doesn't load | `docker compose ps`. Wait about 30 s after start, then check `docker compose logs jenkins` |
| `python: not found` in a build | You used "Execute Windows batch command". Switch to **Execute shell** |
| `Cannot connect to the Docker daemon` | `docker compose restart jenkins-docker jenkins` |
| Port 8080 already in use | Change `"8080:8080"` to e.g. `"8081:8080"` in `docker-compose.yml` and browse to `localhost:8081` |
| Lost admin password / want a clean slate | `docker compose down -v`, then `docker compose up -d --build` |
