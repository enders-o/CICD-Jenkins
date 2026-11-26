// Optional pipeline version of the SamplePythonApp_Build job (bonus).
pipeline {
    agent any
    triggers {
        githubPush()             // webhook-triggered builds
        pollSCM('H/5 * * * *')   // fallback polling
    }
    stages {
        stage('Run app') {
            steps { sh 'python --version && python app.py' }
        }
        stage('Test') {
            steps { sh 'python -m pytest -v --junitxml=test-results.xml' }
            post { always { junit 'test-results.xml' } }
        }
        stage('Deploy (Docker)') {
            steps {
                sh '''
                    docker build -t sample-python-app:${BUILD_NUMBER} -t sample-python-app:latest .
                    docker run --rm --name sample-python-app-${BUILD_NUMBER} sample-python-app:${BUILD_NUMBER}
                '''
            }
        }
    }
}
