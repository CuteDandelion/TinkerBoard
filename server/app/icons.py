"""Isoflow / FossFLOW icon catalog and resolution."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

DEFAULT_ICON = "server"
ICON_CDN = "https://isoflow-public.s3.eu-west-2.amazonaws.com/isopacks"

# id|name|collection|is_isometric
_CATALOG_TEXT = """\
block|block|isoflow|1
cache|cache|isoflow|1
cardterminal|cardterminal|isoflow|1
cloud|cloud|isoflow|1
cronjob|cronjob|isoflow|1
cube|cube|isoflow|1
desktop|desktop|isoflow|1
diamond|diamond|isoflow|1
dns|dns|isoflow|1
document|document|isoflow|1
firewall|firewall|isoflow|1
function-module|function-module|isoflow|1
image|image|isoflow|1
laptop|laptop|isoflow|1
loadbalancer|loadbalancer|isoflow|1
lock|lock|isoflow|1
mail|mail|isoflow|1
mailmultiple|mailmultiple|isoflow|1
mobiledevice|mobiledevice|isoflow|1
office|office|isoflow|1
package-module|package-module|isoflow|1
paymentcard|paymentcard|isoflow|1
plane|plane|isoflow|1
printer|printer|isoflow|1
pyramid|pyramid|isoflow|1
queue|queue|isoflow|1
router|router|isoflow|1
server|server|isoflow|1
speech|speech|isoflow|1
sphere|sphere|isoflow|1
storage|storage|isoflow|1
switch-module|switch-module|isoflow|1
tower|tower|isoflow|1
truck-2|truck-2|isoflow|1
truck|truck|isoflow|1
user|user|isoflow|1
vm|vm|isoflow|1
_aws_|_aws_|aws|0
aws-activate|aws-activate|aws|0
aws-alexa-for-business|aws-alexa-for-business|aws|0
aws-amplify|aws-amplify|aws|0
aws-analytics|aws-analytics|aws|0
aws-apache-mxnet-on-aws|aws-apache-mxnet-on-aws|aws|0
aws-api-gateway|aws-api-gateway|aws|0
aws-app-mesh|aws-app-mesh|aws|0
aws-app-runner|aws-app-runner|aws|0
aws-appconfig|aws-appconfig|aws|0
aws-appflow|aws-appflow|aws|0
aws-application-auto-scaling|aws-application-auto-scaling|aws|0
aws-application-cost-profiler|aws-application-cost-profiler|aws|0
aws-application-discovery-service|aws-application-discovery-service|aws|0
aws-application-integration|aws-application-integration|aws|0
aws-application-migration-service|aws-application-migration-service|aws|0
aws-appstream|aws-appstream|aws|0
aws-appsync|aws-appsync|aws|0
aws-artifact|aws-artifact|aws|0
aws-athena|aws-athena|aws|0
aws-audit-manager|aws-audit-manager|aws|0
aws-augmented-ai-a2i|aws-augmented-ai-a2i|aws|0
aws-aurora|aws-aurora|aws|0
aws-auto-scaling|aws-auto-scaling|aws|0
aws-backint-agent|aws-backint-agent|aws|0
aws-backup|aws-backup|aws|0
aws-batch|aws-batch|aws|0
aws-billing-conductor|aws-billing-conductor|aws|0
aws-blockchain|aws-blockchain|aws|0
aws-bottlerocket|aws-bottlerocket|aws|0
aws-braket|aws-braket|aws|0
aws-budgets|aws-budgets|aws|0
aws-business-applications|aws-business-applications|aws|0
aws-certificate-manager|aws-certificate-manager|aws|0
aws-chatbot|aws-chatbot|aws|0
aws-chime-sdk|aws-chime-sdk|aws|0
aws-chime-voice-connector|aws-chime-voice-connector|aws|0
aws-chime|aws-chime|aws|0
aws-client-vpn|aws-client-vpn|aws|0
aws-cloud-control-api|aws-cloud-control-api|aws|0
aws-cloud-development-kit|aws-cloud-development-kit|aws|0
aws-cloud-directory|aws-cloud-directory|aws|0
aws-cloud-financial-management|aws-cloud-financial-management|aws|0
aws-cloud-map|aws-cloud-map|aws|0
aws-cloud-wan|aws-cloud-wan|aws|0
aws-cloud9|aws-cloud9|aws|0
aws-cloudendure-disaster-recovery|aws-cloudendure-disaster-recovery|aws|0
aws-cloudformation|aws-cloudformation|aws|0
aws-cloudfront|aws-cloudfront|aws|0
aws-cloudhsm|aws-cloudhsm|aws|0
aws-cloudsearch|aws-cloudsearch|aws|0
aws-cloudshell|aws-cloudshell|aws|0
aws-cloudtrail|aws-cloudtrail|aws|0
aws-cloudwatch|aws-cloudwatch|aws|0
aws-codeartifact|aws-codeartifact|aws|0
aws-codebuild|aws-codebuild|aws|0
aws-codecommit|aws-codecommit|aws|0
aws-codedeploy|aws-codedeploy|aws|0
aws-codeguru|aws-codeguru|aws|0
aws-codepipeline|aws-codepipeline|aws|0
aws-codestar|aws-codestar|aws|0
aws-codewhisperer|aws-codewhisperer|aws|0
aws-cognito|aws-cognito|aws|0
aws-command-line-interface|aws-command-line-interface|aws|0
aws-comprehend-medical|aws-comprehend-medical|aws|0
aws-comprehend|aws-comprehend|aws|0
aws-compute-optimizer|aws-compute-optimizer|aws|0
aws-compute|aws-compute|aws|0
aws-config|aws-config|aws|0
aws-connect|aws-connect|aws|0
aws-console-mobile-application|aws-console-mobile-application|aws|0
aws-containers|aws-containers|aws|0
aws-control-tower|aws-control-tower|aws|0
aws-corretto|aws-corretto|aws|0
aws-cost-and-usage-report|aws-cost-and-usage-report|aws|0
aws-cost-explorer|aws-cost-explorer|aws|0
aws-customer-enablement|aws-customer-enablement|aws|0
aws-data-exchange|aws-data-exchange|aws|0
aws-data-pipeline|aws-data-pipeline|aws|0
aws-database-migration-service|aws-database-migration-service|aws|0
aws-database|aws-database|aws|0
aws-datasync|aws-datasync|aws|0
aws-deep-learning-amis|aws-deep-learning-amis|aws|0
aws-deep-learning-containers|aws-deep-learning-containers|aws|0
aws-deepcomposer|aws-deepcomposer|aws|0
aws-deeplens|aws-deeplens|aws|0
aws-deepracer|aws-deepracer|aws|0
aws-detective|aws-detective|aws|0
aws-developer-tools|aws-developer-tools|aws|0
aws-device-farm|aws-device-farm|aws|0
aws-devops-guru|aws-devops-guru|aws|0
aws-direct-connect|aws-direct-connect|aws|0
aws-directory-service|aws-directory-service|aws|0
aws-distro-for-opentelemetry|aws-distro-for-opentelemetry|aws|0
aws-documentdb|aws-documentdb|aws|0
aws-dynamodb|aws-dynamodb|aws|0
aws-ec2-auto-scaling|aws-ec2-auto-scaling|aws|0
aws-ec2-image-builder|aws-ec2-image-builder|aws|0
aws-ec2-m5n|aws-ec2-m5n|aws|0
aws-ec2-r5n|aws-ec2-r5n|aws|0
aws-ec2|aws-ec2|aws|0
aws-ecs-anywhere|aws-ecs-anywhere|aws|0
aws-efs|aws-efs|aws|0
aws-eks-anywhere|aws-eks-anywhere|aws|0
aws-eks-cloud|aws-eks-cloud|aws|0
aws-eks-distro|aws-eks-distro|aws|0
aws-elastic-beanstalk|aws-elastic-beanstalk|aws|0
aws-elastic-block-store|aws-elastic-block-store|aws|0
aws-elastic-container-kubernetes|aws-elastic-container-kubernetes|aws|0
aws-elastic-container-registry|aws-elastic-container-registry|aws|0
aws-elastic-container-service|aws-elastic-container-service|aws|0
aws-elastic-fabric-adapter|aws-elastic-fabric-adapter|aws|0
aws-elastic-inference|aws-elastic-inference|aws|0
aws-elastic-kubernetes-service|aws-elastic-kubernetes-service|aws|0
aws-elastic-load-balancing|aws-elastic-load-balancing|aws|0
aws-elastic-transcoder|aws-elastic-transcoder|aws|0
aws-elasticache|aws-elasticache|aws|0
aws-elemental-appliances-&-software|aws-elemental-appliances-&-software|aws|0
aws-elemental-conductor|aws-elemental-conductor|aws|0
aws-elemental-delta|aws-elemental-delta|aws|0
aws-elemental-link|aws-elemental-link|aws|0
aws-elemental-live|aws-elemental-live|aws|0
aws-elemental-mediaconnect|aws-elemental-mediaconnect|aws|0
aws-elemental-mediaconvert|aws-elemental-mediaconvert|aws|0
aws-elemental-medialive|aws-elemental-medialive|aws|0
aws-elemental-mediapackage|aws-elemental-mediapackage|aws|0
aws-elemental-mediastore|aws-elemental-mediastore|aws|0
aws-elemental-mediatailor|aws-elemental-mediatailor|aws|0
aws-elemental-server|aws-elemental-server|aws|0
aws-emr|aws-emr|aws|0
aws-end-user-computing|aws-end-user-computing|aws|0
aws-eventbridge|aws-eventbridge|aws|0
aws-express-workflows|aws-express-workflows|aws|0
aws-fargate|aws-fargate|aws|0
aws-fault-injection-simulator|aws-fault-injection-simulator|aws|0
aws-finspace|aws-finspace|aws|0
aws-firewall-manager|aws-firewall-manager|aws|0
aws-forecast|aws-forecast|aws|0
aws-fraud-detector|aws-fraud-detector|aws|0
aws-freertos|aws-freertos|aws|0
aws-front-end-web-mobile|aws-front-end-web-mobile|aws|0
aws-fsx-for-lustre|aws-fsx-for-lustre|aws|0
aws-fsx-for-netapp-ontap|aws-fsx-for-netapp-ontap|aws|0
aws-fsx-for-openzfs|aws-fsx-for-openzfs|aws|0
aws-fsx-for-wfs|aws-fsx-for-wfs|aws|0
aws-fsx|aws-fsx|aws|0
aws-game-tech|aws-game-tech|aws|0
aws-gamekit|aws-gamekit|aws|0
aws-gamelift|aws-gamelift|aws|0
aws-gamesparks|aws-gamesparks|aws|0
aws-genomics-cli|aws-genomics-cli|aws|0
aws-global-accelerator|aws-global-accelerator|aws|0
aws-glue-databrew|aws-glue-databrew|aws|0
aws-glue-elastic-views|aws-glue-elastic-views|aws|0
aws-glue|aws-glue|aws|0
aws-ground-station|aws-ground-station|aws|0
aws-guardduty|aws-guardduty|aws|0
aws-healthlake|aws-healthlake|aws|0
aws-honeycode|aws-honeycode|aws|0
aws-iam-identity-center|aws-iam-identity-center|aws|0
aws-identity-and-access-management|aws-identity-and-access-management|aws|0
aws-inspector|aws-inspector|aws|0
aws-interactive-video-service|aws-interactive-video-service|aws|0
aws-internet-of-things|aws-internet-of-things|aws|0
aws-iot-1-click|aws-iot-1-click|aws|0
aws-iot-analytics|aws-iot-analytics|aws|0
aws-iot-button|aws-iot-button|aws|0
aws-iot-core|aws-iot-core|aws|0
aws-iot-device-defender|aws-iot-device-defender|aws|0
aws-iot-device-management|aws-iot-device-management|aws|0
aws-iot-edukit|aws-iot-edukit|aws|0
aws-iot-events|aws-iot-events|aws|0
aws-iot-expresslink|aws-iot-expresslink|aws|0
aws-iot-fleetwise|aws-iot-fleetwise|aws|0
aws-iot-greengrass|aws-iot-greengrass|aws|0
aws-iot-roborunner|aws-iot-roborunner|aws|0
aws-iot-sitewise|aws-iot-sitewise|aws|0
aws-iot-things-graph|aws-iot-things-graph|aws|0
aws-iot-twinmaker|aws-iot-twinmaker|aws|0
aws-iq|aws-iq|aws|0
aws-kendra|aws-kendra|aws|0
aws-key-management-service|aws-key-management-service|aws|0
aws-keyspaces|aws-keyspaces|aws|0
aws-kinesis-data-analytics|aws-kinesis-data-analytics|aws|0
aws-kinesis-data-streams|aws-kinesis-data-streams|aws|0
aws-kinesis-firehose|aws-kinesis-firehose|aws|0
aws-kinesis-video-streams|aws-kinesis-video-streams|aws|0
aws-kinesis|aws-kinesis|aws|0
aws-lake-formation|aws-lake-formation|aws|0
aws-lambda|aws-lambda|aws|0
aws-launch-wizard|aws-launch-wizard|aws|0
aws-lex|aws-lex|aws|0
aws-license-manager|aws-license-manager|aws|0
aws-lightsail|aws-lightsail|aws|0
aws-local-zones|aws-local-zones|aws|0
aws-location-service|aws-location-service|aws|0
aws-lookout-for-equipment|aws-lookout-for-equipment|aws|0
aws-lookout-for-metrics|aws-lookout-for-metrics|aws|0
aws-lookout-for-vision|aws-lookout-for-vision|aws|0
aws-machine-learning|aws-machine-learning|aws|0
aws-macie|aws-macie|aws|0
aws-mainframe-modernization|aws-mainframe-modernization|aws|0
aws-managed-blockchain|aws-managed-blockchain|aws|0
aws-managed-grafana|aws-managed-grafana|aws|0
aws-managed-service-for-prometheus|aws-managed-service-for-prometheus|aws|0
aws-managed-services|aws-managed-services|aws|0
aws-managed-streaming-for-apache-kafka|aws-managed-streaming-for-apache-kafka|aws|0
aws-managed-workflows-for-apache-airflow|aws-managed-workflows-for-apache-airflow|aws|0
aws-management-console|aws-management-console|aws|0
aws-management-governance|aws-management-governance|aws|0
aws-marketplace|aws-marketplace|aws|0
aws-media-services|aws-media-services|aws|0
aws-memorydb-for-redis|aws-memorydb-for-redis|aws|0
aws-migration-evaluator|aws-migration-evaluator|aws|0
aws-migration-hub|aws-migration-hub|aws|0
aws-migration-transfer|aws-migration-transfer|aws|0
aws-monitron|aws-monitron|aws|0
aws-mq|aws-mq|aws|0
aws-neptune|aws-neptune|aws|0
aws-network-firewall|aws-network-firewall|aws|0
aws-networking-content-delivery|aws-networking-content-delivery|aws|0
aws-neuron|aws-neuron|aws|0
aws-nice-dcv|aws-nice-dcv|aws|0
aws-nice-enginframe|aws-nice-enginframe|aws|0
aws-nimble-studio|aws-nimble-studio|aws|0
aws-nitro-enclaves|aws-nitro-enclaves|aws|0
aws-open-3d-engine|aws-open-3d-engine|aws|0
aws-opensearch-service|aws-opensearch-service|aws|0
aws-opsworks|aws-opsworks|aws|0
aws-organizations|aws-organizations|aws|0
aws-outposts-family|aws-outposts-family|aws|0
aws-outposts-rack|aws-outposts-rack|aws|0
aws-outposts-servers|aws-outposts-servers|aws|0
aws-panorama|aws-panorama|aws|0
aws-parallelcluster|aws-parallelcluster|aws|0
aws-personal-health-dashboard|aws-personal-health-dashboard|aws|0
aws-personalize|aws-personalize|aws|0
aws-pinpoint-apis|aws-pinpoint-apis|aws|0
aws-pinpoint|aws-pinpoint|aws|0
aws-polly|aws-polly|aws|0
aws-private-5g|aws-private-5g|aws|0
aws-privatelink|aws-privatelink|aws|0
aws-professional-services|aws-professional-services|aws|0
aws-proton|aws-proton|aws|0
aws-quantum-ledger-database|aws-quantum-ledger-database|aws|0
aws-quantum-technologies|aws-quantum-technologies|aws|0
aws-quicksight|aws-quicksight|aws|0
aws-rds-on-vmware|aws-rds-on-vmware|aws|0
aws-rds|aws-rds|aws|0
aws-red-hat-openshift|aws-red-hat-openshift|aws|0
aws-redshift|aws-redshift|aws|0
aws-rekognition|aws-rekognition|aws|0
aws-repost|aws-repost|aws|0
aws-reserved-instance-reporting|aws-reserved-instance-reporting|aws|0
aws-resilience-hub|aws-resilience-hub|aws|0
aws-resource-access-manager|aws-resource-access-manager|aws|0
aws-robomaker|aws-robomaker|aws|0
aws-robotics|aws-robotics|aws|0
aws-route-53|aws-route-53|aws|0
aws-s3-on-outposts|aws-s3-on-outposts|aws|0
aws-sagemaker-ground-truth|aws-sagemaker-ground-truth|aws|0
aws-sagemaker-studio-lab|aws-sagemaker-studio-lab|aws|0
aws-sagemaker|aws-sagemaker|aws|0
aws-satellite|aws-satellite|aws|0
aws-savings-plans|aws-savings-plans|aws|0
aws-secrets-manager|aws-secrets-manager|aws|0
aws-security-hub|aws-security-hub|aws|0
aws-security-identity-compliance|aws-security-identity-compliance|aws|0
aws-server-migration-service|aws-server-migration-service|aws|0
aws-serverless-application-repository|aws-serverless-application-repository|aws|0
aws-serverless|aws-serverless|aws|0
aws-service-catalog|aws-service-catalog|aws|0
aws-shield|aws-shield|aws|0
aws-signer|aws-signer|aws|0
aws-simple-email-service|aws-simple-email-service|aws|0
aws-simple-notification-service|aws-simple-notification-service|aws|0
aws-simple-queue-service|aws-simple-queue-service|aws|0
aws-simple-storage-service-glacier|aws-simple-storage-service-glacier|aws|0
aws-simple-storage-service|aws-simple-storage-service|aws|0
aws-site-to-site-vpn|aws-site-to-site-vpn|aws|0
aws-snowball-edge|aws-snowball-edge|aws|0
aws-snowball|aws-snowball|aws|0
aws-snowcone|aws-snowcone|aws|0
aws-snowmobile|aws-snowmobile|aws|0
aws-step-functions|aws-step-functions|aws|0
aws-storage-gateway|aws-storage-gateway|aws|0
aws-storage|aws-storage|aws|0
aws-sumerian|aws-sumerian|aws|0
aws-support|aws-support|aws|0
aws-systems-manager-incident-manager|aws-systems-manager-incident-manager|aws|0
aws-systems-manager|aws-systems-manager|aws|0
aws-tensorflow-on-aws|aws-tensorflow-on-aws|aws|0
aws-textract|aws-textract|aws|0
aws-thinkbox-deadline|aws-thinkbox-deadline|aws|0
aws-thinkbox-frost|aws-thinkbox-frost|aws|0
aws-thinkbox-krakatoa|aws-thinkbox-krakatoa|aws|0
aws-thinkbox-sequoia|aws-thinkbox-sequoia|aws|0
aws-thinkbox-stoke|aws-thinkbox-stoke|aws|0
aws-thinkbox-xmesh|aws-thinkbox-xmesh|aws|0
aws-timestream|aws-timestream|aws|0
aws-tools-and-sdks|aws-tools-and-sdks|aws|0
aws-torchserve|aws-torchserve|aws|0
aws-training-certification|aws-training-certification|aws|0
aws-transcribe|aws-transcribe|aws|0
aws-transfer-family|aws-transfer-family|aws|0
aws-transit-gateway|aws-transit-gateway|aws|0
aws-translate|aws-translate|aws|0
aws-trusted-advisor|aws-trusted-advisor|aws|0
aws-vmware-cloud-on-aws|aws-vmware-cloud-on-aws|aws|0
aws-vr-ar|aws-vr-ar|aws|0
aws-waf|aws-waf|aws|0
aws-wavelength|aws-wavelength|aws|0
aws-well-architected-tool|aws-well-architected-tool|aws|0
aws-workdocs-sdk|aws-workdocs-sdk|aws|0
aws-workdocs|aws-workdocs|aws|0
aws-worklink|aws-worklink|aws|0
aws-workmail|aws-workmail|aws|0
aws-workspaces-web|aws-workspaces-web|aws|0
aws-workspaces|aws-workspaces|aws|0
aws-x-ray|aws-x-ray|aws|0
_azure_|_azure_|azure|0
azure-aad-licenses|azure-aad-licenses|azure|0
azure-abs-member|azure-abs-member|azure|0
azure-acs-solutions-builder|azure-acs-solutions-builder|azure|0
azure-active-directory-connect-health|azure-active-directory-connect-health|azure|0
azure-active-directory|azure-active-directory|azure|0
azure-activity-log|azure-activity-log|azure|0
azure-ad-b2c|azure-ad-b2c|azure|0
azure-ad-domain-services|azure-ad-domain-services|azure|0
azure-ad-identity-protection|azure-ad-identity-protection|azure|0
azure-ad-privilege-identity-management|azure-ad-privilege-identity-management|azure|0
azure-ad-roles-and-administrators|azure-ad-roles-and-administrators|azure|0
azure-advisor|azure-advisor|azure|0
azure-alerts|azure-alerts|azure|0
azure-all-resources|azure-all-resources|azure|0
azure-analysis-services|azure-analysis-services|azure|0
azure-api-connections|azure-api-connections|azure|0
azure-api-for-fhir|azure-api-for-fhir|azure|0
azure-api-management-services|azure-api-management-services|azure|0
azure-api-proxy|azure-api-proxy|azure|0
azure-app-configuration|azure-app-configuration|azure|0
azure-app-registrations|azure-app-registrations|azure|0
azure-app-service-certificates|azure-app-service-certificates|azure|0
azure-app-service-domains|azure-app-service-domains|azure|0
azure-app-service-environments|azure-app-service-environments|azure|0
azure-app-service-plans|azure-app-service-plans|azure|0
azure-app-services|azure-app-services|azure|0
azure-applens|azure-applens|azure|0
azure-application-gateways|azure-application-gateways|azure|0
azure-application-insights|azure-application-insights|azure|0
azure-application-security-groups|azure-application-security-groups|azure|0
azure-applied-ai|azure-applied-ai|azure|0
azure-aquila|azure-aquila|azure|0
azure-arc|azure-arc|azure|0
azure-automanaged-vm|azure-automanaged-vm|azure|0
azure-automation-accounts|azure-automation-accounts|azure|0
azure-availability-sets|azure-availability-sets|azure|0
azure-avs-vm|azure-avs-vm|azure|0
azure-avs|azure-avs|azure|0
azure-azurite|azure-azurite|azure|0
azure-backlog|azure-backlog|azure|0
azure-backup-center|azure-backup-center|azure|0
azure-bare-metal-infrastructure|azure-bare-metal-infrastructure|azure|0
azure-bastions|azure-bastions|azure|0
azure-batch-accounts|azure-batch-accounts|azure|0
azure-batch-ai|azure-batch-ai|azure|0
azure-biz-talk|azure-biz-talk|azure|0
azure-blob-block|azure-blob-block|azure|0
azure-blob-page|azure-blob-page|azure|0
azure-blockchain-applications|azure-blockchain-applications|azure|0
azure-blockchain-service|azure-blockchain-service|azure|0
azure-blueprints|azure-blueprints|azure|0
azure-bot-services|azure-bot-services|azure|0
azure-branch|azure-branch|azure|0
azure-browser|azure-browser|azure|0
azure-bug|azure-bug|azure|0
azure-builds|azure-builds|azure|0
azure-cache-redis|azure-cache-redis|azure|0
azure-cache|azure-cache|azure|0
azure-capacity|azure-capacity|azure|0
azure-cdn-profiles|azure-cdn-profiles|azure|0
azure-ceres|azure-ceres|azure|0
azure-chaos-studio|azure-chaos-studio|azure|0
azure-client-apps|azure-client-apps|azure|0
azure-cloud-services-classic|azure-cloud-services-classic|azure|0
azure-cloud-services-extended-support|azure-cloud-services-extended-support|azure|0
azure-cloud-shell|azure-cloud-shell|azure|0
azure-cloudtest|azure-cloudtest|azure|0
azure-code|azure-code|azure|0
azure-cognitive-services|azure-cognitive-services|azure|0
azure-collaborative-service|azure-collaborative-service|azure|0
azure-commit|azure-commit|azure|0
azure-communication-services|azure-communication-services|azure|0
azure-compliance-center|azure-compliance-center|azure|0
azure-compliance|azure-compliance|azure|0
azure-compute-galleries|azure-compute-galleries|azure|0
azure-conditional-access|azure-conditional-access|azure|0
azure-confidential-ledger|azure-confidential-ledger|azure|0
azure-connected-cache|azure-connected-cache|azure|0
azure-connected-vehicle-platform|azure-connected-vehicle-platform|azure|0
azure-connections|azure-connections|azure|0
azure-consortium|azure-consortium|azure|0
azure-container-app-environments|azure-container-app-environments|azure|0
azure-container-instances|azure-container-instances|azure|0
azure-container-registries|azure-container-registries|azure|0
azure-controls-horizontal|azure-controls-horizontal|azure|0
azure-controls|azure-controls|azure|0
azure-cosmos-db|azure-cosmos-db|azure|0
azure-cost-alerts|azure-cost-alerts|azure|0
azure-cost-analysis|azure-cost-analysis|azure|0
azure-cost-budgets|azure-cost-budgets|azure|0
azure-cost-management-and-billing|azure-cost-management-and-billing|azure|0
azure-cost-management|azure-cost-management|azure|0
azure-counter|azure-counter|azure|0
azure-cubes|azure-cubes|azure|0
azure-custom-azure-ad-roles|azure-custom-azure-ad-roles|azure|0
azure-custom-ip-prefix|azure-custom-ip-prefix|azure|0
azure-customer-lockbox-for-microsoft-azure|azure-customer-lockbox-for-microsoft-azure|azure|0
azure-dashboard-hub|azure-dashboard-hub|azure|0
azure-dashboard|azure-dashboard|azure|0
azure-data-box-edge|azure-data-box-edge|azure|0
azure-data-box|azure-data-box|azure|0
azure-data-catalog|azure-data-catalog|azure|0
azure-data-explorer-clusters|azure-data-explorer-clusters|azure|0
azure-data-factory|azure-data-factory|azure|0
azure-data-lake-analytics|azure-data-lake-analytics|azure|0
azure-data-lake-storage-gen1|azure-data-lake-storage-gen1|azure|0
azure-data-lake-store-gen1|azure-data-lake-store-gen1|azure|0
azure-data-share-invitations|azure-data-share-invitations|azure|0
azure-data-shares|azure-data-shares|azure|0
azure-database-mariadb-server|azure-database-mariadb-server|azure|0
azure-database-migration-services|azure-database-migration-services|azure|0
azure-database-mysql-server|azure-database-mysql-server|azure|0
azure-database-postgresql-server-group|azure-database-postgresql-server-group|azure|0
azure-database-postgresql-server|azure-database-postgresql-server|azure|0
azure-databricks|azure-databricks|azure|0
azure-ddos-protection-plans|azure-ddos-protection-plans|azure|0
azure-dedicated-hsm|azure-dedicated-hsm|azure|0
azure-defender|azure-defender|azure|0
azure-detonation|azure-detonation|azure|0
azure-dev-console|azure-dev-console|azure|0
azure-device-compliance|azure-device-compliance|azure|0
azure-device-configuration|azure-device-configuration|azure|0
azure-device-enrollment|azure-device-enrollment|azure|0
azure-device-provisioning-services|azure-device-provisioning-services|azure|0
azure-device-security-apple|azure-device-security-apple|azure|0
azure-device-security-google|azure-device-security-google|azure|0
azure-device-security-windows|azure-device-security-windows|azure|0
azure-device-update-iot-hub|azure-device-update-iot-hub|azure|0
azure-devices|azure-devices|azure|0
azure-devops|azure-devops|azure|0
azure-devtest-labs|azure-devtest-labs|azure|0
azure-diagnostics-settings|azure-diagnostics-settings|azure|0
azure-digital-twins|azure-digital-twins|azure|0
azure-disk-encryption-sets|azure-disk-encryption-sets|azure|0
azure-disk-pool|azure-disk-pool|azure|0
azure-disks-classic|azure-disks-classic|azure|0
azure-disks-snapshots|azure-disks-snapshots|azure|0
azure-disks|azure-disks|azure|0
azure-dns-private-resolver|azure-dns-private-resolver|azure|0
azure-dns-zones|azure-dns-zones|azure|0
azure-download|azure-download|azure|0
azure-ebooks|azure-ebooks|azure|0
azure-edge-hardware-center|azure-edge-hardware-center|azure|0
azure-edge-management|azure-edge-management|azure|0
azure-education|azure-education|azure|0
azure-elastic-job-agents|azure-elastic-job-agents|azure|0
azure-endpoint-analytics|azure-endpoint-analytics|azure|0
azure-enterprise-applications|azure-enterprise-applications|azure|0
azure-error|azure-error|azure|0
azure-event-grid-domains|azure-event-grid-domains|azure|0
azure-event-grid-subscriptions|azure-event-grid-subscriptions|azure|0
azure-event-grid-topics|azure-event-grid-topics|azure|0
azure-event-hub-clusters|azure-event-hub-clusters|azure|0
azure-event-hubs|azure-event-hubs|azure|0
azure-exchange-access|azure-exchange-access|azure|0
azure-exchange-on-premises-access|azure-exchange-on-premises-access|azure|0
azure-experimentation-studio|azure-experimentation-studio|azure|0
azure-expressroute-circuits|azure-expressroute-circuits|azure|0
azure-expressroute-direct|azure-expressroute-direct|azure|0
azure-extendedsecurityupdates|azure-extendedsecurityupdates|azure|0
azure-extensions|azure-extensions|azure|0
azure-fiji|azure-fiji|azure|0
azure-file|azure-file|azure|0
azure-files|azure-files|azure|0
azure-fileshare|azure-fileshare|azure|0
azure-firewall-manager|azure-firewall-manager|azure|0
azure-firewalls|azure-firewalls|azure|0
azure-folder-blank|azure-folder-blank|azure|0
azure-folder-website|azure-folder-website|azure|0
azure-free-services|azure-free-services|azure|0
azure-front-doors|azure-front-doors|azure|0
azure-ftp|azure-ftp|azure|0
azure-function-apps|azure-function-apps|azure|0
azure-gear|azure-gear|azure|0
azure-genomics-accounts|azure-genomics-accounts|azure|0
azure-genomics|azure-genomics|azure|0
azure-globe-error|azure-globe-error|azure|0
azure-globe-success|azure-globe-success|azure|0
azure-globe-warning|azure-globe-warning|azure|0
azure-grafana|azure-grafana|azure|0
azure-groups|azure-groups|azure|0
azure-guide|azure-guide|azure|0
azure-hcp-cache|azure-hcp-cache|azure|0
azure-hd-insight-clusters|azure-hd-insight-clusters|azure|0
azure-heart|azure-heart|azure|0
azure-help-and-support|azure-help-and-support|azure|0
azure-host-groups|azure-host-groups|azure|0
azure-hosts|azure-hosts|azure|0
azure-hpc-workbench|azure-hpc-workbench|azure|0
azure-hybrid-center|azure-hybrid-center|azure|0
azure-identity-governance|azure-identity-governance|azure|0
azure-image-definition|azure-image-definition|azure|0
azure-image-definitions|azure-image-definitions|azure|0
azure-image-templates|azure-image-templates|azure|0
azure-image-version|azure-image-version|azure|0
azure-image-versions|azure-image-versions|azure|0
azure-image|azure-image|azure|0
azure-images|azure-images|azure|0
azure-import-export-jobs|azure-import-export-jobs|azure|0
azure-industrial-iot|azure-industrial-iot|azure|0
azure-information-protection|azure-information-protection|azure|0
azure-information|azure-information|azure|0
azure-infrastructure-backup|azure-infrastructure-backup|azure|0
azure-input-output|azure-input-output|azure|0
azure-instance-pools|azure-instance-pools|azure|0
azure-integration-accounts|azure-integration-accounts|azure|0
azure-integration-service-environments|azure-integration-service-environments|azure|0
azure-internet-analyzer-profiles|azure-internet-analyzer-profiles|azure|0
azure-intune-app-protection|azure-intune-app-protection|azure|0
azure-intune-for-education|azure-intune-for-education|azure|0
azure-intune-trends|azure-intune-trends|azure|0
azure-intune|azure-intune|azure|0
azure-iot-central-applications|azure-iot-central-applications|azure|0
azure-iot-edge|azure-iot-edge|azure|0
azure-iot-hub|azure-iot-hub|azure|0
azure-ip-groups|azure-ip-groups|azure|0
azure-journey-hub|azure-journey-hub|azure|0
azure-key-vaults|azure-key-vaults|azure|0
azure-keys|azure-keys|azure|0
azure-kubernetes-services|azure-kubernetes-services|azure|0
azure-lab-services|azure-lab-services|azure|0
azure-language-services|azure-language-services|azure|0
azure-launch-portal|azure-launch-portal|azure|0
azure-learn|azure-learn|azure|0
azure-lighthouse|azure-lighthouse|azure|0
azure-load-balancer-hub|azure-load-balancer-hub|azure|0
azure-load-balancers|azure-load-balancers|azure|0
azure-load-test|azure-load-test|azure|0
azure-load-testing|azure-load-testing|azure|0
azure-local-network-gateways|azure-local-network-gateways|azure|0
azure-location|azure-location|azure|0
azure-log-analytics-workspaces|azure-log-analytics-workspaces|azure|0
azure-log-streaming|azure-log-streaming|azure|0
azure-logic-apps-custom-connector|azure-logic-apps-custom-connector|azure|0
azure-logic-apps|azure-logic-apps|azure|0
azure-machine-learning-studio-classic-web-services|azure-machine-learning-studio-classic-web-services|azure|0
azure-machine-learning-studio-web-service-plans|azure-machine-learning-studio-web-service-plans|azure|0
azure-machine-learning-studio-workspaces|azure-machine-learning-studio-workspaces|azure|0
azure-machine-learning|azure-machine-learning|azure|0
azure-machinesazurearc|azure-machinesazurearc|azure|0
azure-maintenance-configuration|azure-maintenance-configuration|azure|0
azure-managed-applications-center|azure-managed-applications-center|azure|0
azure-managed-database|azure-managed-database|azure|0
azure-managed-desktop|azure-managed-desktop|azure|0
azure-managed-identities|azure-managed-identities|azure|0
azure-managed-instance-apache-cassandra|azure-managed-instance-apache-cassandra|azure|0
azure-managed-service-fabric|azure-managed-service-fabric|azure|0
azure-management-groups|azure-management-groups|azure|0
azure-management-portal|azure-management-portal|azure|0
azure-maps-accounts|azure-maps-accounts|azure|0
azure-marketplace-management|azure-marketplace-management|azure|0
azure-marketplace|azure-marketplace|azure|0
azure-media-file|azure-media-file|azure|0
azure-media-service|azure-media-service|azure|0
azure-media|azure-media|azure|0
azure-mesh-applications|azure-mesh-applications|azure|0
azure-metrics-advisor|azure-metrics-advisor|azure|0
azure-metrics|azure-metrics|azure|0
azure-migrate|azure-migrate|azure|0
azure-mindaro|azure-mindaro|azure|0
azure-mission-landing-zone|azure-mission-landing-zone|azure|0
azure-mobile-engagement|azure-mobile-engagement|azure|0
azure-mobile|azure-mobile|azure|0
azure-modular-data-center|azure-modular-data-center|azure|0
azure-module|azure-module|azure|0
azure-monitor-dashboard|azure-monitor-dashboard|azure|0
azure-monitor|azure-monitor|azure|0
azure-multi-tenancy|azure-multi-tenancy|azure|0
azure-my-customers|azure-my-customers|azure|0
azure-nat|azure-nat|azure|0
azure-netapp-files|azure-netapp-files|azure|0
azure-network-function-manager|azure-network-function-manager|azure|0
azure-network-interfaces|azure-network-interfaces|azure|0
azure-network-manager|azure-network-manager|azure|0
azure-network-security-groups|azure-network-security-groups|azure|0
azure-network-watcher|azure-network-watcher|azure|0
azure-notification-hub-namespaces|azure-notification-hub-namespaces|azure|0
azure-notification-hubs|azure-notification-hubs|azure|0
azure-object-understanding|azure-object-understanding|azure|0
azure-offers|azure-offers|azure|0
azure-on-premises-data-gateways|azure-on-premises-data-gateways|azure|0
azure-open-supply-chain-platform|azure-open-supply-chain-platform|azure|0
azure-operation-log-classic|azure-operation-log-classic|azure|0
azure-orbital|azure-orbital|azure|0
azure-os-images-classic|azure-os-images-classic|azure|0
azure-outbound-connection|azure-outbound-connection|azure|0
azure-partner-namespace|azure-partner-namespace|azure|0
azure-partner-registration|azure-partner-registration|azure|0
azure-partner-topic|azure-partner-topic|azure|0
azure-peering-service|azure-peering-service|azure|0
azure-pim|azure-pim|azure|0
azure-plans|azure-plans|azure|0
azure-policy|azure-policy|azure|0
azure-power-up|azure-power-up|azure|0
azure-power|azure-power|azure|0
azure-powershell|azure-powershell|azure|0
azure-preview-features|azure-preview-features|azure|0
azure-preview|azure-preview|azure|0
azure-private-link-hub|azure-private-link-hub|azure|0
azure-private-link-service|azure-private-link-service|azure|0
azure-private-link|azure-private-link|azure|0
azure-private-mobile-network|azure-private-mobile-network|azure|0
azure-process-explorer|azure-process-explorer|azure|0
azure-production-ready-database|azure-production-ready-database|azure|0
azure-proximity-placement-groups|azure-proximity-placement-groups|azure|0
azure-public-ip-addresses-classic|azure-public-ip-addresses-classic|azure|0
azure-public-ip-addresses|azure-public-ip-addresses|azure|0
azure-public-ip-prefixes|azure-public-ip-prefixes|azure|0
azure-purview-accounts|azure-purview-accounts|azure|0
azure-quickstart-center|azure-quickstart-center|azure|0
azure-quotas|azure-quotas|azure|0
azure-recent|azure-recent|azure|0
azure-recovery-services-vaults|azure-recovery-services-vaults|azure|0
azure-region-management|azure-region-management|azure|0
azure-relays|azure-relays|azure|0
azure-remote-rendering|azure-remote-rendering|azure|0
azure-reservations|azure-reservations|azure|0
azure-reserved-capacity-groups|azure-reserved-capacity-groups|azure|0
azure-reserved-capacity|azure-reserved-capacity|azure|0
azure-reserved-ip-addresses-classic|azure-reserved-ip-addresses-classic|azure|0
azure-resource-explorer|azure-resource-explorer|azure|0
azure-resource-graph-explorer|azure-resource-graph-explorer|azure|0
azure-resource-group-list|azure-resource-group-list|azure|0
azure-resource-groups|azure-resource-groups|azure|0
azure-resource-linked|azure-resource-linked|azure|0
azure-resource-management-private-link|azure-resource-management-private-link|azure|0
azure-resource-mover|azure-resource-mover|azure|0
azure-restore-points-collections|azure-restore-points-collections|azure|0
azure-restore-points|azure-restore-points|azure|0
azure-route-filters|azure-route-filters|azure|0
azure-route-tables|azure-route-tables|azure|0
azure-rtos|azure-rtos|azure|0
azure-sap-azure-monitor|azure-sap-azure-monitor|azure|0
azure-savings-plan|azure-savings-plan|azure|0
azure-scale|azure-scale|azure|0
azure-scheduler-job-collections|azure-scheduler-job-collections|azure|0
azure-scheduler|azure-scheduler|azure|0
azure-search-grid|azure-search-grid|azure|0
azure-search-services|azure-search-services|azure|0
azure-search|azure-search|azure|0
azure-security-baselines|azure-security-baselines|azure|0
azure-security-center|azure-security-center|azure|0
azure-sendgrid-accounts|azure-sendgrid-accounts|azure|0
azure-sentinel|azure-sentinel|azure|0
azure-server-farm|azure-server-farm|azure|0
azure-service-bus|azure-service-bus|azure|0
azure-service-catalog-mad|azure-service-catalog-mad|azure|0
azure-service-endpoint-policies|azure-service-endpoint-policies|azure|0
azure-service-fabric-clusters|azure-service-fabric-clusters|azure|0
azure-service-health|azure-service-health|azure|0
azure-service-providers|azure-service-providers|azure|0
azure-shared-image-galleries|azure-shared-image-galleries|azure|0
azure-signalr|azure-signalr|azure|0
azure-software-as-a-service|azure-software-as-a-service|azure|0
azure-software-updates|azure-software-updates|azure|0
azure-solutions|azure-solutions|azure|0
azure-sonic-dash|azure-sonic-dash|azure|0
azure-spatial-anchor-accounts|azure-spatial-anchor-accounts|azure|0
azure-sphere|azure-sphere|azure|0
azure-spot-vm|azure-spot-vm|azure|0
azure-spot-vmss|azure-spot-vmss|azure|0
azure-spring-cloud|azure-spring-cloud|azure|0
azure-sql-data-warehouses|azure-sql-data-warehouses|azure|0
azure-sql-database|azure-sql-database|azure|0
azure-sql-edge|azure-sql-edge|azure|0
azure-sql-elastic-pools|azure-sql-elastic-pools|azure|0
azure-sql-managed-instance|azure-sql-managed-instance|azure|0
azure-sql-server-registries|azure-sql-server-registries|azure|0
azure-sql-server-stretch-databases|azure-sql-server-stretch-databases|azure|0
azure-sql-server|azure-sql-server|azure|0
azure-sql-vm|azure-sql-vm|azure|0
azure-sql|azure-sql|azure|0
azure-ssd|azure-ssd|azure|0
azure-ssh-keys|azure-ssh-keys|azure|0
azure-ssis-lift-and-shift-ir|azure-ssis-lift-and-shift-ir|azure|0
azure-stack-edge|azure-stack-edge|azure|0
azure-stack|azure-stack|azure|0
azure-static-apps|azure-static-apps|azure|0
azure-storage-accounts-classic|azure-storage-accounts-classic|azure|0
azure-storage-accounts|azure-storage-accounts|azure|0
azure-storage-azure-files|azure-storage-azure-files|azure|0
azure-storage-container|azure-storage-container|azure|0
azure-storage-explorer|azure-storage-explorer|azure|0
azure-storage-queue|azure-storage-queue|azure|0
azure-storage-sync-services|azure-storage-sync-services|azure|0
azure-storage-tasks|azure-storage-tasks|azure|0
azure-storsimple-data-managers|azure-storsimple-data-managers|azure|0
azure-storsimple-device-managers|azure-storsimple-device-managers|azure|0
azure-stream-analytics-jobs|azure-stream-analytics-jobs|azure|0
azure-subscriptions|azure-subscriptions|azure|0
azure-support-center-blue|azure-support-center-blue|azure|0
azure-synapse-analytics|azure-synapse-analytics|azure|0
azure-system-topic|azure-system-topic|azure|0
azure-table|azure-table|azure|0
azure-tag|azure-tag|azure|0
azure-tags|azure-tags|azure|0
azure-template-specs|azure-template-specs|azure|0
azure-templates|azure-templates|azure|0
azure-tenant-properties|azure-tenant-properties|azure|0
azure-tenant-status|azure-tenant-status|azure|0
azure-test-base|azure-test-base|azure|0
azure-tfs-vc-repository|azure-tfs-vc-repository|azure|0
azure-time-series-data-sets|azure-time-series-data-sets|azure|0
azure-time-series-insights-access-policies|azure-time-series-insights-access-policies|azure|0
azure-time-series-insights-environments|azure-time-series-insights-environments|azure|0
azure-time-series-insights-event-sources|azure-time-series-insights-event-sources|azure|0
azure-token-service|azure-token-service|azure|0
azure-toolbox|azure-toolbox|azure|0
azure-traffic-manager-profiles|azure-traffic-manager-profiles|azure|0
azure-translator-text|azure-translator-text|azure|0
azure-troubleshoot|azure-troubleshoot|azure|0
azure-universal-print|azure-universal-print|azure|0
azure-update-center|azure-update-center|azure|0
azure-updates|azure-updates|azure|0
azure-user-privacy|azure-user-privacy|azure|0
azure-user-subscriptions|azure-user-subscriptions|azure|0
azure-users|azure-users|azure|0
azure-verifiable-credentials|azure-verifiable-credentials|azure|0
azure-versions|azure-versions|azure|0
azure-virtual-clusters|azure-virtual-clusters|azure|0
azure-virtual-machine|azure-virtual-machine|azure|0
azure-virtual-machines-classic|azure-virtual-machines-classic|azure|0
azure-virtual-network-gateways|azure-virtual-network-gateways|azure|0
azure-virtual-networks-classic|azure-virtual-networks-classic|azure|0
azure-virtual-networks|azure-virtual-networks|azure|0
azure-virtual-router|azure-virtual-router|azure|0
azure-virtual-wans|azure-virtual-wans|azure|0
azure-vm-application-definition|azure-vm-application-definition|azure|0
azure-vm-application-version|azure-vm-application-version|azure|0
azure-vm-images-classic|azure-vm-images-classic|azure|0
azure-vm-scale-sets|azure-vm-scale-sets|azure|0
azure-wac|azure-wac|azure|0
azure-web-app-database|azure-web-app-database|azure|0
azure-web-application-firewall-policieswaf|azure-web-application-firewall-policieswaf|azure|0
azure-web-jobs|azure-web-jobs|azure|0
azure-web-slots|azure-web-slots|azure|0
azure-web-test|azure-web-test|azure|0
azure-website-power|azure-website-power|azure|0
azure-website-staging|azure-website-staging|azure|0
azure-windows-notification-services|azure-windows-notification-services|azure|0
azure-windows-virtual-desktop|azure-windows-virtual-desktop|azure|0
azure-windows10-core-services|azure-windows10-core-services|azure|0
azure-workbooks|azure-workbooks|azure|0
azure-worker-container-app|azure-worker-container-app|azure|0
azure-workflow|azure-workflow|azure|0
azure-workspaces|azure-workspaces|azure|0
azureattestation|azureattestation|azure|0
_gcp_|_gcp_|gcp|0
gcp-access-context-manager|gcp-access-context-manager|gcp|0
gcp-administration|gcp-administration|gcp|0
gcp-advanced-agent-modeling|gcp-advanced-agent-modeling|gcp|0
gcp-advanced-solutions-lab|gcp-advanced-solutions-lab|gcp|0
gcp-agent-assist|gcp-agent-assist|gcp|0
gcp-ai-hub|gcp-ai-hub|gcp|0
gcp-ai-platform-unified|gcp-ai-platform-unified|gcp|0
gcp-ai-platform|gcp-ai-platform|gcp|0
gcp-analytics-hub|gcp-analytics-hub|gcp|0
gcp-anthos-config-management|gcp-anthos-config-management|gcp|0
gcp-anthos-service-mesh|gcp-anthos-service-mesh|gcp|0
gcp-anthos|gcp-anthos|gcp|0
gcp-api-analytics|gcp-api-analytics|gcp|0
gcp-api-monetization|gcp-api-monetization|gcp|0
gcp-api|gcp-api|gcp|0
gcp-apigee-api-platform|gcp-apigee-api-platform|gcp|0
gcp-apigee-sense|gcp-apigee-sense|gcp|0
gcp-app-engine|gcp-app-engine|gcp|0
gcp-artifact-registry|gcp-artifact-registry|gcp|0
gcp-asset-inventory|gcp-asset-inventory|gcp|0
gcp-assured-workloads|gcp-assured-workloads|gcp|0
gcp-automl-natural-language|gcp-automl-natural-language|gcp|0
gcp-automl-tables|gcp-automl-tables|gcp|0
gcp-automl-translation|gcp-automl-translation|gcp|0
gcp-automl-video-intelligence|gcp-automl-video-intelligence|gcp|0
gcp-automl-vision|gcp-automl-vision|gcp|0
gcp-automl|gcp-automl|gcp|0
gcp-bare-metal-solutions|gcp-bare-metal-solutions|gcp|0
gcp-batch|gcp-batch|gcp|0
gcp-beyondcorp|gcp-beyondcorp|gcp|0
gcp-bigquery|gcp-bigquery|gcp|0
gcp-bigtable|gcp-bigtable|gcp|0
gcp-billing|gcp-billing|gcp|0
gcp-binary-authorization|gcp-binary-authorization|gcp|0
gcp-catalog|gcp-catalog|gcp|0
gcp-certificate-authority-service|gcp-certificate-authority-service|gcp|0
gcp-certificate-manager|gcp-certificate-manager|gcp|0
gcp-cloud-api-gateway|gcp-cloud-api-gateway|gcp|0
gcp-cloud-apis|gcp-cloud-apis|gcp|0
gcp-cloud-armor|gcp-cloud-armor|gcp|0
gcp-cloud-asset-inventory|gcp-cloud-asset-inventory|gcp|0
gcp-cloud-audit-logs|gcp-cloud-audit-logs|gcp|0
gcp-cloud-build|gcp-cloud-build|gcp|0
gcp-cloud-cdn|gcp-cloud-cdn|gcp|0
gcp-cloud-code|gcp-cloud-code|gcp|0
gcp-cloud-composer|gcp-cloud-composer|gcp|0
gcp-cloud-data-fusion|gcp-cloud-data-fusion|gcp|0
gcp-cloud-deploy|gcp-cloud-deploy|gcp|0
gcp-cloud-deployment-manager|gcp-cloud-deployment-manager|gcp|0
gcp-cloud-dns|gcp-cloud-dns|gcp|0
gcp-cloud-domains|gcp-cloud-domains|gcp|0
gcp-cloud-ekm|gcp-cloud-ekm|gcp|0
gcp-cloud-endpoints|gcp-cloud-endpoints|gcp|0
gcp-cloud-external-ip-addresses|gcp-cloud-external-ip-addresses|gcp|0
gcp-cloud-firewall-rules|gcp-cloud-firewall-rules|gcp|0
gcp-cloud-for-marketing|gcp-cloud-for-marketing|gcp|0
gcp-cloud-functions|gcp-cloud-functions|gcp|0
gcp-cloud-generic|gcp-cloud-generic|gcp|0
gcp-cloud-gpu|gcp-cloud-gpu|gcp|0
gcp-cloud-healthcare-api|gcp-cloud-healthcare-api|gcp|0
gcp-cloud-healthcare-marketplace|gcp-cloud-healthcare-marketplace|gcp|0
gcp-cloud-hsm|gcp-cloud-hsm|gcp|0
gcp-cloud-ids|gcp-cloud-ids|gcp|0
gcp-cloud-inference-api|gcp-cloud-inference-api|gcp|0
gcp-cloud-interconnect|gcp-cloud-interconnect|gcp|0
gcp-cloud-jobs-api|gcp-cloud-jobs-api|gcp|0
gcp-cloud-load-balancing|gcp-cloud-load-balancing|gcp|0
gcp-cloud-logging|gcp-cloud-logging|gcp|0
gcp-cloud-media-edge|gcp-cloud-media-edge|gcp|0
gcp-cloud-monitoring|gcp-cloud-monitoring|gcp|0
gcp-cloud-nat|gcp-cloud-nat|gcp|0
gcp-cloud-natural-language-api|gcp-cloud-natural-language-api|gcp|0
gcp-cloud-network|gcp-cloud-network|gcp|0
gcp-cloud-ops|gcp-cloud-ops|gcp|0
gcp-cloud-optimization-ai---fleet-routing-api|gcp-cloud-optimization-ai---fleet-routing-api|gcp|0
gcp-cloud-optimization-ai|gcp-cloud-optimization-ai|gcp|0
gcp-cloud-router|gcp-cloud-router|gcp|0
gcp-cloud-routes|gcp-cloud-routes|gcp|0
gcp-cloud-run-for-anthos|gcp-cloud-run-for-anthos|gcp|0
gcp-cloud-run|gcp-cloud-run|gcp|0
gcp-cloud-scheduler|gcp-cloud-scheduler|gcp|0
gcp-cloud-security-scanner|gcp-cloud-security-scanner|gcp|0
gcp-cloud-shell|gcp-cloud-shell|gcp|0
gcp-cloud-spanner|gcp-cloud-spanner|gcp|0
gcp-cloud-sql|gcp-cloud-sql|gcp|0
gcp-cloud-storage|gcp-cloud-storage|gcp|0
gcp-cloud-tasks|gcp-cloud-tasks|gcp|0
gcp-cloud-test-lab|gcp-cloud-test-lab|gcp|0
gcp-cloud-tpu|gcp-cloud-tpu|gcp|0
gcp-cloud-translation-api|gcp-cloud-translation-api|gcp|0
gcp-cloud-vision-api|gcp-cloud-vision-api|gcp|0
gcp-cloud-vpn|gcp-cloud-vpn|gcp|0
gcp-compute-engine|gcp-compute-engine|gcp|0
gcp-configuration-management|gcp-configuration-management|gcp|0
gcp-connectivity-test|gcp-connectivity-test|gcp|0
gcp-connectors|gcp-connectors|gcp|0
gcp-contact-center-ai|gcp-contact-center-ai|gcp|0
gcp-container-optimized-os|gcp-container-optimized-os|gcp|0
gcp-container-registry|gcp-container-registry|gcp|0
gcp-data-catalog|gcp-data-catalog|gcp|0
gcp-data-labeling|gcp-data-labeling|gcp|0
gcp-data-layers|gcp-data-layers|gcp|0
gcp-data-loss-prevention-api|gcp-data-loss-prevention-api|gcp|0
gcp-data-qna|gcp-data-qna|gcp|0
gcp-data-studio|gcp-data-studio|gcp|0
gcp-data-transfer|gcp-data-transfer|gcp|0
gcp-database-migration-service|gcp-database-migration-service|gcp|0
gcp-dataflow|gcp-dataflow|gcp|0
gcp-datalab|gcp-datalab|gcp|0
gcp-dataplex|gcp-dataplex|gcp|0
gcp-datapol|gcp-datapol|gcp|0
gcp-dataprep|gcp-dataprep|gcp|0
gcp-dataproc-metastore|gcp-dataproc-metastore|gcp|0
gcp-dataproc|gcp-dataproc|gcp|0
gcp-datashare|gcp-datashare|gcp|0
gcp-datastore|gcp-datastore|gcp|0
gcp-datastream|gcp-datastream|gcp|0
gcp-debugger|gcp-debugger|gcp|0
gcp-developer-portal|gcp-developer-portal|gcp|0
gcp-dialogflow-cx|gcp-dialogflow-cx|gcp|0
gcp-dialogflow-insights|gcp-dialogflow-insights|gcp|0
gcp-dialogflow|gcp-dialogflow|gcp|0
gcp-document-ai|gcp-document-ai|gcp|0
gcp-early-access-center|gcp-early-access-center|gcp|0
gcp-error-reporting|gcp-error-reporting|gcp|0
gcp-eventarc|gcp-eventarc|gcp|0
gcp-filestore|gcp-filestore|gcp|0
gcp-financial-services-marketplace|gcp-financial-services-marketplace|gcp|0
gcp-firestore|gcp-firestore|gcp|0
gcp-fleet-engine|gcp-fleet-engine|gcp|0
gcp-free-trial|gcp-free-trial|gcp|0
gcp-game-servers|gcp-game-servers|gcp|0
gcp-gce-systems-management|gcp-gce-systems-management|gcp|0
gcp-genomics|gcp-genomics|gcp|0
gcp-gke-on-prem|gcp-gke-on-prem|gcp|0
gcp-google-cloud-marketplace|gcp-google-cloud-marketplace|gcp|0
gcp-google-kubernetes-engine|gcp-google-kubernetes-engine|gcp|0
gcp-google-maps-platform|gcp-google-maps-platform|gcp|0
gcp-healthcare-nlp-api|gcp-healthcare-nlp-api|gcp|0
gcp-home|gcp-home|gcp|0
gcp-identity-and-access-management|gcp-identity-and-access-management|gcp|0
gcp-identity-aware-proxy|gcp-identity-aware-proxy|gcp|0
gcp-identity-platform|gcp-identity-platform|gcp|0
gcp-iot-core|gcp-iot-core|gcp|0
gcp-iot-edge|gcp-iot-edge|gcp|0
gcp-key-access-justifications|gcp-key-access-justifications|gcp|0
gcp-key-management-service|gcp-key-management-service|gcp|0
gcp-kuberun|gcp-kuberun|gcp|0
gcp-launcher|gcp-launcher|gcp|0
gcp-local-ssd|gcp-local-ssd|gcp|0
gcp-looker|gcp-looker|gcp|0
gcp-managed-service-for-microsoft-active-directory|gcp-managed-service-for-microsoft-active-directory|gcp|0
gcp-media-translation-api|gcp-media-translation-api|gcp|0
gcp-memorystore|gcp-memorystore|gcp|0
gcp-migrate-for-anthos|gcp-migrate-for-anthos|gcp|0
gcp-migrate-for-compute-engine|gcp-migrate-for-compute-engine|gcp|0
gcp-my-cloud|gcp-my-cloud|gcp|0
gcp-network-connectivity-center|gcp-network-connectivity-center|gcp|0
gcp-network-intelligence-center|gcp-network-intelligence-center|gcp|0
gcp-network-security|gcp-network-security|gcp|0
gcp-network-tiers|gcp-network-tiers|gcp|0
gcp-network-topology|gcp-network-topology|gcp|0
gcp-onboarding|gcp-onboarding|gcp|0
gcp-os-configuration-management|gcp-os-configuration-management|gcp|0
gcp-os-inventory-management|gcp-os-inventory-management|gcp|0
gcp-os-patch-management|gcp-os-patch-management|gcp|0
gcp-partner-interconnect|gcp-partner-interconnect|gcp|0
gcp-partner-portal|gcp-partner-portal|gcp|0
gcp-performance-dashboard|gcp-performance-dashboard|gcp|0
gcp-permissions|gcp-permissions|gcp|0
gcp-persistent-disk|gcp-persistent-disk|gcp|0
gcp-phishing-protection|gcp-phishing-protection|gcp|0
gcp-policy-analyzer|gcp-policy-analyzer|gcp|0
gcp-premium-network-tier|gcp-premium-network-tier|gcp|0
gcp-private-connectivity|gcp-private-connectivity|gcp|0
gcp-private-service-connect|gcp-private-service-connect|gcp|0
gcp-producer-portal|gcp-producer-portal|gcp|0
gcp-profiler|gcp-profiler|gcp|0
gcp-project|gcp-project|gcp|0
gcp-pubsub|gcp-pubsub|gcp|0
gcp-quantum-engine|gcp-quantum-engine|gcp|0
gcp-quotas|gcp-quotas|gcp|0
gcp-real-world-insights|gcp-real-world-insights|gcp|0
gcp-recommendations-ai|gcp-recommendations-ai|gcp|0
gcp-release-notes|gcp-release-notes|gcp|0
gcp-retail-api|gcp-retail-api|gcp|0
gcp-risk-manager|gcp-risk-manager|gcp|0
gcp-runtime-config|gcp-runtime-config|gcp|0
gcp-secret-manager|gcp-secret-manager|gcp|0
gcp-security-command-center|gcp-security-command-center|gcp|0
gcp-security-health-advisor|gcp-security-health-advisor|gcp|0
gcp-security-key-enforcement|gcp-security-key-enforcement|gcp|0
gcp-security|gcp-security|gcp|0
gcp-service-discovery|gcp-service-discovery|gcp|0
gcp-speech-to-text|gcp-speech-to-text|gcp|0
gcp-stackdriver|gcp-stackdriver|gcp|0
gcp-standard-network-tier|gcp-standard-network-tier|gcp|0
gcp-stream-suite|gcp-stream-suite|gcp|0
gcp-support|gcp-support|gcp|0
gcp-tensorflow-enterprise|gcp-tensorflow-enterprise|gcp|0
gcp-text-to-speech|gcp-text-to-speech|gcp|0
gcp-tools-for-powershell|gcp-tools-for-powershell|gcp|0
gcp-trace|gcp-trace|gcp|0
gcp-traffic-director|gcp-traffic-director|gcp|0
gcp-transfer-appliance|gcp-transfer-appliance|gcp|0
gcp-transfer|gcp-transfer|gcp|0
gcp-user-preferences|gcp-user-preferences|gcp|0
gcp-vertexai|gcp-vertexai|gcp|0
gcp-video-intelligence-api|gcp-video-intelligence-api|gcp|0
gcp-virtual-private-cloud|gcp-virtual-private-cloud|gcp|0
gcp-visual-inspection|gcp-visual-inspection|gcp|0
gcp-vmware-engine|gcp-vmware-engine|gcp|0
gcp-web-risk|gcp-web-risk|gcp|0
gcp-web-security-scanner|gcp-web-security-scanner|gcp|0
gcp-workflows|gcp-workflows|gcp|0
gcp-workload-identity-pool|gcp-workload-identity-pool|gcp|0
_k8s_|_k8s_|kubernetes|0
k8s-api|k8s-api|kubernetes|0
k8s-c-c-m|k8s-c-c-m|kubernetes|0
k8s-c-m1|k8s-c-m1|kubernetes|0
k8s-c-role|k8s-c-role|kubernetes|0
k8s-cm|k8s-cm|kubernetes|0
k8s-control-plane|k8s-control-plane|kubernetes|0
k8s-crb|k8s-crb|kubernetes|0
k8s-crd|k8s-crd|kubernetes|0
k8s-cronjob|k8s-cronjob|kubernetes|0
k8s-deploy|k8s-deploy|kubernetes|0
k8s-ds|k8s-ds|kubernetes|0
k8s-ep|k8s-ep|kubernetes|0
k8s-etcd|k8s-etcd|kubernetes|0
k8s-group|k8s-group|kubernetes|0
k8s-hpa|k8s-hpa|kubernetes|0
k8s-ing|k8s-ing|kubernetes|0
k8s-job|k8s-job|kubernetes|0
k8s-k-proxy|k8s-k-proxy|kubernetes|0
k8s-kubelet|k8s-kubelet|kubernetes|0
k8s-limits|k8s-limits|kubernetes|0
k8s-netpol|k8s-netpol|kubernetes|0
k8s-node|k8s-node|kubernetes|0
k8s-ns|k8s-ns|kubernetes|0
k8s-pod|k8s-pod|kubernetes|0
k8s-psp|k8s-psp|kubernetes|0
k8s-pv|k8s-pv|kubernetes|0
k8s-pvc|k8s-pvc|kubernetes|0
k8s-quota|k8s-quota|kubernetes|0
k8s-rb|k8s-rb|kubernetes|0
k8s-role|k8s-role|kubernetes|0
k8s-rs|k8s-rs|kubernetes|0
k8s-sa|k8s-sa|kubernetes|0
k8s-sc|k8s-sc|kubernetes|0
k8s-sched|k8s-sched|kubernetes|0
k8s-secret|k8s-secret|kubernetes|0
k8s-sts|k8s-sts|kubernetes|0
k8s-svc|k8s-svc|kubernetes|0
k8s-user|k8s-user|kubernetes|0
k8s-vol|k8s-vol|kubernetes|0
"""

_ALIASES: dict[str, str] = {
    'web': 'desktop',
    'website': 'desktop',
    'frontend': 'desktop',
    'browser': 'desktop',
    'app': 'desktop',
    'api': 'function-module',
    'gateway': 'function-module',
    'endpoint': 'function-module',
    'database': 'storage',
    'db': 'storage',
    'postgres': 'storage',
    'postgresql': 'storage',
    'mysql': 'storage',
    'sql': 'storage',
    'redis': 'cache',
    'cdn': 'cloud',
    'cloudfront': 'aws-cloudfront',
    'alb': 'loadbalancer',
    'elb': 'loadbalancer',
    'lb': 'loadbalancer',
    'load-balancer': 'loadbalancer',
    'load_balancer': 'loadbalancer',
    's3': 'storage',
    'rds': 'storage',
    'aurora': 'storage',
    'dynamo': 'storage',
    'dynamodb': 'storage',
    'cognito': 'lock',
    'ecs': 'cube',
    'eks': 'cube',
    'fargate': 'cube',
    'elasticache': 'cache',
    'route53': 'dns',
    'route 53': 'dns',
    'sqs': 'queue',
    'switch': 'switch-module',
    'client': 'laptop',
    'mobile': 'mobiledevice',
    'phone': 'mobiledevice',
    'function': 'function-module',
    'lambda': 'function-module',
    'container': 'cube',
    'k8s': 'cube',
    'kubernetes': 'cube',
    'auth': 'lock',
    'email': 'mail',
    'docs': 'document',
    'cron': 'cronjob',
    'package': 'package-module',
    'payment': 'paymentcard',
    'card': 'paymentcard',
    'terminal': 'cardterminal',
    'chat': 'speech',
}

DEFAULT_COLORS: list[dict[str, str]] = [
    {"id": "color1", "value": "#a5b8f3"},
    {"id": "color2", "value": "#bbadfb"},
    {"id": "color3", "value": "#f4eb8e"},
    {"id": "color4", "value": "#f0aca9"},
    {"id": "color5", "value": "#fad6ac"},
    {"id": "color6", "value": "#a8dc9d"},
    {"id": "color7", "value": "#b3e5e3"},
]


@lru_cache(maxsize=1)
def _rows() -> tuple[tuple[str, str, str, bool], ...]:
    rows: list[tuple[str, str, str, bool]] = []
    for line in _CATALOG_TEXT.splitlines():
        line = line.strip()
        if not line:
            continue
        icon_id, name, collection, isometric = line.split("|")
        rows.append((icon_id, name, collection, isometric == "1"))
    return tuple(rows)


@lru_cache(maxsize=1)
def _by_id() -> dict[str, tuple[str, str, str, bool]]:
    return {row[0].lower(): row for row in _rows()}


def icon_url(icon_id: str, collection: str) -> str:
    return f"{ICON_CDN}/{collection}/{icon_id}.svg"


def icon_object(icon_id: str, name: str, collection: str, isometric: bool) -> dict[str, Any]:
    return {
        "id": icon_id,
        "name": name,
        "url": icon_url(icon_id, collection),
        "collection": collection,
        "isIsometric": isometric,
    }


def all_icons() -> list[dict[str, Any]]:
    return [icon_object(*row) for row in _rows()]


def isoflow_icons() -> list[dict[str, Any]]:
    return [icon_object(*row) for row in _rows() if row[2] == "isoflow"]


def lookup_icon(icon_id: str) -> dict[str, Any] | None:
    row = _by_id().get(icon_id.lower())
    if row is None:
        return None
    return icon_object(*row)


def resolve_icon(icon: str | None) -> tuple[str, bool]:
    """Return `(icon_id, used_fallback)`."""
    raw = (icon or "").strip()
    if not raw:
        return DEFAULT_ICON, True
    key = raw.lower()
    row = _by_id().get(key)
    if row is not None:
        return row[0], False
    alias = _ALIASES.get(key)
    if alias is not None:
        aliased = _by_id().get(alias.lower())
        if aliased is not None:
            return aliased[0], False
    return DEFAULT_ICON, True


_NAME_PHRASES: tuple[tuple[str, str], ...] = (
    ("cloudfront", "aws-cloudfront"),
    ("api gateway", "function-module"),
    ("load balancer", "loadbalancer"),
    ("route 53", "dns"),
    ("route53", "dns"),
    ("elasticache", "cache"),
    ("web app", "desktop"),
    ("postgres", "storage"),
    ("postgresql", "storage"),
    ("dynamodb", "storage"),
    ("cognito", "lock"),
    ("fargate", "cube"),
)


def icon_for_name(name: str) -> str | None:
    """Catalog id inferred from a component name, or None."""
    key = re.sub(r"\s+", " ", (name or "").strip().lower())
    if not key:
        return None
    collapsed = key.replace(" ", "").replace("-", "").replace("_", "")
    for needle, icon_id in _NAME_PHRASES:
        if needle in key or needle.replace(" ", "") in collapsed:
            resolved, fallback = resolve_icon(icon_id)
            if not fallback:
                return resolved
    alias = _ALIASES.get(key) or _ALIASES.get(collapsed)
    if alias is not None:
        resolved, fallback = resolve_icon(alias)
        if not fallback:
            return resolved
    for token in key.replace("-", " ").replace("_", " ").split():
        alias = _ALIASES.get(token)
        if alias is None:
            continue
        resolved, fallback = resolve_icon(alias)
        if not fallback:
            return resolved
        found = lookup_icon(token)
        if found is not None:
            return str(found["id"])
    found = lookup_icon(key) or lookup_icon(collapsed)
    if found is not None:
        return str(found["id"])
    return None


def search_icons(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Return compact catalog hits. Alias-first, prefer isoflow, at most 5."""
    cap = max(1, min(int(limit), 5))
    q = (query or "").strip().lower().replace("_", " ").replace("-", " ")
    results: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(row: tuple[str, str, str, bool]) -> None:
        icon_id, name, collection, isometric = row
        if icon_id in seen:
            return
        seen.add(icon_id)
        results.append(
            {
                "id": icon_id,
                "name": name,
                "collection": collection,
                "isIsometric": isometric,
            }
        )

    if not q:
        for row in _rows():
            if row[2] == "isoflow":
                add(row)
            if len(results) >= cap:
                break
        return results

    alias_key = q.replace(" ", "")
    alias = _ALIASES.get(q) or _ALIASES.get(alias_key)
    if alias is not None:
        aliased = _by_id().get(alias.lower())
        if aliased is not None:
            add(aliased)

    scored: list[tuple[int, tuple[str, str, str, bool]]] = []
    tokens = [tok for tok in q.split() if tok]
    for row in _rows():
        icon_id, name, collection, _isometric = row
        id_l = icon_id.lower().replace("-", " ").replace("_", " ")
        name_l = name.lower().replace("-", " ").replace("_", " ")
        blob = f"{id_l} {name_l} {collection.lower()}"
        if q == id_l or q == name_l:
            score = 100
        elif q in id_l or q in name_l:
            score = 60
        elif all(tok in blob for tok in tokens):
            score = 30
        else:
            continue
        if collection == "isoflow":
            score += 10
        if _isometric:
            score += 5
        scored.append((score, row))
    scored.sort(key=lambda item: (-item[0], item[1][0]))
    for _score, row in scored:
        add(row)
        if len(results) >= cap:
            break
    return results
