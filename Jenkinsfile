pipeline {
    agent any

    environment {
        DOCKER_IMAGE = 'sacos-motor-api:latest'
    }

    stages {
        stage('Checkout') {
            steps {
                echo 'Checking out SaCoS 5000 source code...'
                checkout scm
            }
        }
        
        stage('Toolchain: C++ Build & Test') {
            steps {
                echo 'Executing internal toolchain: Compiling C++ ECU modules...'
                // Using our python automation script for the heavy lifting
                sh 'python sacos_deploy.py --build-cpp'
            }
        }

        stage('Toolchain: Python Core Unit Tests') {
            steps {
                echo 'Executing internal toolchain: Running Physics unit tests...'
                sh 'python sacos_deploy.py --test'
            }
        }

        stage('Build Docker Image') {
            steps {
                echo 'Building cloud microservice container...'
                sh 'python sacos_deploy.py --docker'
            }
        }
    }

    post {
        always {
            echo 'Pipeline execution complete.'
        }
        success {
            echo 'Deployment successful. Engine simulation is safe for commissioning.'
        }
        failure {
            error 'Pipeline failed! Fix the codebase before releasing to Automation Engineers.'
        }
    }
}
