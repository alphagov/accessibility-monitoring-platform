init:
	docker compose --file Dockerfiles/docker-compose.yml up -d \
		&& uv pip install --upgrade pip \
		&& uv pip install -r requirements_for_test.txt \
		&& npm i --legacy-peer-deps \
		&& make static_files_process \
		&& make collect_static \
		&& psql postgres://admin:secret@localhost:5432/postgres -c "create database accessibility_monitoring_app;" \
		&& python prepare_local_db.py \
		&& ./manage.py migrate \
		&& echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin@email.com', 'admin@email.com', 'secret')" | python manage.py shell \
		&& echo "email: admin@email.com & password: secret"

freeze_requirements: # Pin all requirements including sub dependencies into requirements.txt
	uv pip compile --upgrade requirements.in --output-file requirements.txt

clean_local:
	docker compose --file Dockerfiles/docker-compose.yml down
	rm -rf ./data
	rm -rf ./node_modules
	rm -rf ./venv
	rm ./.env

start:
	python manage.py runserver 8081

start_report_viewer:
	python manage_report_viewer.py runserver 8082

start_local_db:
	docker compose --file Dockerfiles/docker-compose.yml up -d

stop_local_db:
	docker compose --file Dockerfiles/docker-compose.yml down

static_files_process:
	node pulp/init.js ./accessibility_monitoring_platform_settings.json --nowatch

static_files_process_watch:
	node pulp/init.js ./accessibility_monitoring_platform_settings.json

collect_static:
	python3 manage.py collectstatic --noinput
	python3 manage_report_viewer.py collectstatic --noinput

test_accessibility_monitoring_platform:
	python manage.py collectstatic --noinput \
		&& coverage run -m -p pytest --ignore="stack_tests/"  --ignore="report_viewer/" -c pytest.ini \
		&& coverage run --source='./accessibility_monitoring_platform/' -p manage.py test accessibility_monitoring_platform/ \
		&& coverage combine \
		&& coverage report --skip-covered \
		&& coverage erase

test_report_viewer:
	python manage_report_viewer.py collectstatic --noinput \
		&& coverage run -m -p pytest --ignore="stack_tests/"  --ignore="accessibility_monitoring_platform/" -c pytest_report_viewer.ini \
		&& coverage combine \
		&& coverage report --skip-covered \
		&& coverage erase

test:
	make static_files_process
	make test_accessibility_monitoring_platform
	make test_report_viewer
	pytest terraform_stack/tests
	npm test

int_test:
	docker compose --file stack_tests/integration_tests/docker-compose.yml up --abort-on-container-exit

local_stack_up:
	docker compose --file docker-compose-full-stack.yml  up --build

local_stack_make_admin:
	docker compose exec web sh -c "echo \"from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin@email.com', 'admin@email.com', 'secret')\" | python manage.py shell"

local_stack_cleanup:
	rm -r data/postgres-data-full-stack

prototype_reload_database:
	python aws_prototype/main.py -b reload_database

terraform_deploy_prototype:
	python terraform_stack/terraform_deploy/terraform_deployment.py --environment proto --function up

terraform_breakdown_prototype:
	python terraform_stack/terraform_deploy/terraform_deployment.py --environment proto --function down

terraform_reset_prototype_db:
	python terraform_stack/terraform_deploy/terraform_deployment.py --environment proto --function reset_db

terraform_create_account_prototype:
	python terraform_stack/terraform_deploy/terraform_deployment.py --environment proto --function create_dummy_account

terraform_list_environments:
	python terraform_stack/terraform_deploy/terraform_deployment.py --environment proto --function ls

terraform_local_stack_up:
	docker compose --file Dockerfiles/docker-compose-full-stack.yml  up --build

prod_logs_one_day:
	aws logs tail /ecs/amp-app-prod-env --since 24h --format short \
		> "prod-ecs-$$(date '+%Y-%m-%d_%H-%M-%S').log"
