#!/bin/bash

# Configuration
REGION="us-east-1"
INSTANCE_NAME="shl-backend"
AMI_ID="ami-0c55b159cbfafe1f0" # Amazon Linux 2023 AMI
INSTANCE_TYPE="t3.medium"
KEY_NAME="shl-deploy-key"

echo "Checking for existing instance..."
INSTANCE_ID=$(aws ec2 describe-instances \
    --filters "Name=tag:Name,Values=$INSTANCE_NAME" "Name=instance-state-name,Values=running" \
    --query "Reservations[0].Instances[0].InstanceId" \
    --output text)

if [ "$INSTANCE_ID" == "None" ]; then
    echo "Creating new EC2 instance..."
    
    # Create Key Pair if not exists
    if ! aws ec2 describe-key-pairs --key-names $KEY_NAME > /dev/null 2>&1; then
        aws ec2 create-key-pair --key-name $KEY_NAME --query 'KeyMaterial' --output text > ${KEY_NAME}.pem
        chmod 400 ${KEY_NAME}.pem
    fi

    # Create Security Group
    SG_ID=$(aws ec2 create-security-group \
        --group-name "shl-backend-sg" \
        --description "Security group for SHL Backend" \
        --query 'GroupId' --output text)
    
    aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 8000 --cidr 0.0.0.0/0
    aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 22 --cidr 0.0.0.0/0

    # Launch Instance
    INSTANCE_ID=$(aws ec2 run-instances \
        --image-id $AMI_ID \
        --count 1 \
        --instance-type $INSTANCE_TYPE \
        --key-name $KEY_NAME \
        --security-group-ids $SG_ID \
        --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME}]" \
        --query 'Instances[0].InstanceId' --output text)
    
    echo "Waiting for instance $INSTANCE_ID to be running..."
    aws ec2 wait instance-running --instance-ids $INSTANCE_ID
fi

PUBLIC_IP=$(aws ec2 describe-instances --instance-ids $INSTANCE_ID --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)

echo "Backend Instance IP: $PUBLIC_IP"
echo "To deploy: "
echo "1. SSH into the instance: ssh -i ${KEY_NAME}.pem ec2-user@$PUBLIC_IP"
echo "2. Install Docker: sudo yum install -y docker && sudo service docker start && sudo usermod -a -G docker ec2-user"
echo "3. Clone repo and run: docker-compose up -d --build"
