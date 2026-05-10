#!/bin/bash

# Configuration
export AWS_PAGER=""
REGION="ap-south-1"
INSTANCE_NAME="shl-backend"
INSTANCE_TYPE="t3.small"
KEY_NAME="shl-deploy-key"
SG_NAME="shl-backend-sg"
SSH_OPTS="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=10"

KEY_PATH="$PWD/${KEY_NAME}.pem"
echo "Checking for existing instance..."
INSTANCE_ID=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=$INSTANCE_NAME" "Name=instance-state-name,Values=running" --query "Reservations[0].Instances[0].InstanceId" --output text --region $REGION)

if [ "$INSTANCE_ID" == "None" ] || [ -z "$INSTANCE_ID" ]; then
    echo "Step 1: Finding AMI..."
    AMI_ID=$(aws ec2 describe-images --owners amazon --filters "Name=name,Values=al2023-ami-2023*-kernel-6.1-x86_64" --query 'sort_by(Images, &CreationDate)[-1].ImageId' --output text --region $REGION)

    echo "Using AMI: $AMI_ID"

    echo "Step 2: Checking for Key Pair..."
    if ! aws ec2 describe-key-pairs --key-names $KEY_NAME --region $REGION > /dev/null 2>&1; then
        echo "Creating Key Pair..."
        aws ec2 create-key-pair --key-name $KEY_NAME --query 'KeyMaterial' --output text --region $REGION > ${KEY_NAME}.pem
        chmod 400 ${KEY_NAME}.pem
    else
        echo "Key Pair exists. Ensure you have ${KEY_NAME}.pem locally."
    fi
    
    echo "Step 3: Checking for Security Group..."
    SG_ID=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$SG_NAME" --query 'SecurityGroups[0].GroupId' --output text --region $REGION 2>/dev/null)

    if [ "$SG_ID" == "None" ] || [ -z "$SG_ID" ]; then
        echo "Creating Security Group..."
        SG_ID=$(aws ec2 create-security-group --group-name "$SG_NAME" --description "Security group for SHL Backend" --query 'GroupId' --output text --region $REGION)
    else
        echo "Security Group exists: $SG_ID"
    fi


    echo "Step 4: Launching Instance..."
    INSTANCE_ID=$(aws ec2 run-instances --image-id $AMI_ID --count 1 --instance-type $INSTANCE_TYPE --key-name $KEY_NAME --security-group-ids $SG_ID --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME}]" --query 'Instances[0].InstanceId' --output text --region $REGION)

    echo "Launched Instance: $INSTANCE_ID"
    echo "Waiting for instance to be running..."
    aws ec2 wait instance-running --instance-ids $INSTANCE_ID --region $REGION
    
    echo "Waiting for SSH to be ready (approx 30s)..."
    sleep 30
else
    echo "Using existing instance: $INSTANCE_ID"
fi

if [ -z "$SG_ID" ] || [ "$SG_ID" == "None" ]; then
    SG_ID=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$SG_NAME" --query 'SecurityGroups[0].GroupId' --output text --region $REGION 2>/dev/null)
fi

if [ -n "$SG_ID" ] && [ "$SG_ID" != "None" ]; then
    aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 8000 --cidr 0.0.0.0/0 --region $REGION 2>/dev/null || true
    aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 22 --cidr 0.0.0.0/0 --region $REGION 2>/dev/null || true
fi

if [ -f "${KEY_NAME}.pem" ]; then
    chmod 400 "${KEY_NAME}.pem" || true
    KEY_PERMS=$(stat -c "%a" "${KEY_NAME}.pem" 2>/dev/null || echo "")
    if [ "$KEY_PERMS" != "400" ]; then
        TEMP_KEY_PATH="/tmp/${KEY_NAME}.pem.$$"
        umask 177
        cp "${KEY_NAME}.pem" "$TEMP_KEY_PATH"
        chmod 400 "$TEMP_KEY_PATH" || true
        KEY_PATH="$TEMP_KEY_PATH"
    fi
fi

PUBLIC_IP=$(aws ec2 describe-instances --instance-ids $INSTANCE_ID --query 'Reservations[0].Instances[0].PublicIpAddress' --output text --region $REGION)

echo "Backend IP: $PUBLIC_IP"

echo "Step 5: Packaging and Uploading Code..."
tar -czf backend.tar.gz --warning=no-file-changed --ignore-failed-read --exclude=venv --exclude=__pycache__ --exclude=.git --exclude=backend.tar.gz --exclude=data --exclude=.env --exclude=.fuse_hidden* .

scp -i ${KEY_PATH} ${SSH_OPTS} backend.tar.gz .env ec2-user@$PUBLIC_IP:/home/ec2-user/
scp -i ${KEY_PATH} ${SSH_OPTS} setup_ec2.sh ec2-user@$PUBLIC_IP:/home/ec2-user/

echo "Step 6: Deploying Code on EC2..."
ssh -i ${KEY_PATH} ${SSH_OPTS} ec2-user@$PUBLIC_IP << 'EOF'
chmod +x setup_ec2.sh
./setup_ec2.sh

mkdir -p app
tar -xzf backend.tar.gz -C app
cd app
mv ../.env .

# In case docker commands fail because user is recently added to group
sudo /usr/local/bin/docker-compose down || true
sudo /usr/local/bin/docker-compose up -d --build
EOF
