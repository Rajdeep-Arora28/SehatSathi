# Deployment guide

## Web release procedure

1. Build the image with Docker Compose or use the GitHub Docker build check. Verify the browser and PostgreSQL jobs for the intended commit.
2. Deploy the desired main branch commit on the existing Render Docker service. Keep PostgreSQL required and synthetic-only server processing enabled. The public site uses the port injected by Render.
3. Check [/health/live](https://sehatsaathi-demo.onrender.com/health/live) for the bundle and [/health/ready](https://sehatsaathi-demo.onrender.com/health/ready) for the database. The existing Render probe at `/_stcore/health` checks liveness. An account outage can return 503 from readiness while the guest site is live. Check both paths.
4. Verify guest review, a disposable synthetic account, sample comparison, PDF export and logout. Delete the temporary account. For a regression, redeploy the previous tested image. Preserve the database and its additive schema migrations.

## Free database continuity

Check the expiry shown in the Render database dashboard. [Render free hosting limits](https://render.com/docs/free) include sleep and database expiry. Before expiry, migrate the complete database to a persistent PostgreSQL service. Use protected transfer and a separate test restore. Include `browser_keys` and preserve the site origin. A fresh database with the same usernames cannot unlock existing local browser records.

Freeze account writes during the final transfer. Change the managed connection through the service configuration and reconcile the Blueprint binding. Keep credentials out of Git, logs and screenshots. Verify the restored account count, health, sign-in, device record access and sample history before retiring the source. A connection failure leaves guest review available while authenticated requests fail closed. A missing database configuration still stops a PostgreSQL-required deployment.

## Local and Render

For local containers run docker compose up --build. The API uses a named SQLite volume and the UI is available on port 8501. The combined image runs python -m app.serve.

The existing Render Blueprint uses a free web service and free PostgreSQL with synthetic-only mode enabled. It is intended for synthetic walkthroughs. Check the current Render free limits and database expiry before relying on it. Do not upgrade the service or database without approval.

## AWS architecture

The unprovisioned infra/aws/stack.yaml template creates an HTTPS application load balancer, one ECS Fargate service, a private encrypted PostgreSQL RDS instance, log group and scoped execution roles. It uses an existing VPC, two public subnets and two private subnets in different availability zones. Tasks have public IPs for outbound image and secret access; their inbound security group accepts only the load balancer. RDS accepts only the task security group.

The template defaults to zero app tasks and synthetic-only mode. It still creates billable infrastructure. It is not a free tier guarantee. Fargate, RDS, load balancing, public IPv4, logs, secrets, image storage and data transfer may incur charges. Review regional estimates and account eligibility in the [AWS Pricing Calculator](https://calculator.aws/), [Fargate pricing](https://aws.amazon.com/fargate/pricing/) and [RDS pricing](https://aws.amazon.com/rds/pricing/). Set a billing budget and alerts; alerts do not stop spending.

## Prerequisites

1. Obtain explicit approval for estimated spend and region. Select an existing VPC with the required subnets and internet routes. An ACM certificate for the public hostname must be issued in the same region.
2. Create an ECR repository and push the tested Docker image. Use an immutable tag or digest. Example after authenticating Docker to ECR:

~~~text
docker build -t sehatsaathi:release .
docker tag sehatsaathi:release ACCOUNT.dkr.ecr.REGION.amazonaws.com/REPOSITORY:RELEASE
docker push ACCOUNT.dkr.ecr.REGION.amazonaws.com/REPOSITORY:RELEASE
~~~

3. In Secrets Manager create an application secret with JSON keys username and password. Username must be sehat_app; generate a strong unique password. Use the default Secrets Manager key or grant the execution roles the appropriate KMS decrypt permission for a customer key.
4. Ensure the deployer has CloudFormation, ECS, RDS, IAM role creation and pass role, ELB, EC2 networking and log permissions. Do not put secret values in shell history or template parameters.

## Review and deploy

Lint locally with cfn-lint. In CloudFormation create a change set using the template and supply VpcId, PublicSubnets, PrivateSubnets, CertificateArn, PublicHost, ImageUri and AppDatabaseSecretArn. Leave DesiredCount at 0. Review the change set and costs before executing it. This creates chargeable resources and requires approval.

After stack creation, run the BootstrapTaskDefinition as a one time Fargate task in one public subnet with the TaskSecurityGroupId output and public IP enabled. The task reads the RDS managed admin secret and creates the restricted application role. Check its exit code is zero and its CloudWatch log reports success. Existing role passwords are not changed by reruns; rotate them through a controlled database procedure.

For example, using an authorized AWS CLI session:

~~~text
aws ecs run-task --cluster CLUSTER_OUTPUT --task-definition BOOTSTRAP_OUTPUT --launch-type FARGATE --platform-version 1.4.0 --network-configuration 'awsvpcConfiguration={subnets=[PUBLIC_SUBNET_ID],securityGroups=[TASK_SECURITY_GROUP_ID],assignPublicIp=ENABLED}'
~~~

Inspect the returned task with aws ecs describe-tasks. Update DesiredCount to 1 only after bootstrap succeeds. Point the public hostname DNS record to the load balancer DNS output. Verify HTTPS, the Streamlit health path, registration and the synthetic example workflow. The API is bound to loopback inside the task.

## Operations and rollback

Use CloudWatch logs and ECS service events for failures. Check RDS connectivity, secret permissions and task health. Deploy a previous immutable image via a reviewed stack update to roll back the application. Database migrations are additive; take and verify a snapshot before updates. Restore to a new instance for database recovery and review compatibility before switching.

Deletion protection is enabled on RDS and the load balancer; the database has a snapshot deletion policy. Do not remove protection or delete the stack without explicit approval and a retention plan. Running resources continue to incur charges. This template has passed local linting; it has not been validated against a live AWS account.

## Production gate

The template forces synthetic-only mode. Real patient use requires independent security and privacy review, a lawful processing basis, malware controls, audit and retention operations, tested backups and recovery, distributed abuse protection, and a reviewed identity design. Consider private task subnets, object storage and a separate worker before scaling. No AWS deployment has been performed by this repository.
