#!/bin/bash

# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ec2-user

# Install Docker Buildx plugin (required for compose build)
BUILDX_VERSION="v0.17.1"
if true; then
	ARCH="$(uname -m)"
	if [ "$ARCH" = "x86_64" ]; then
		ARCH="amd64"
	elif [ "$ARCH" = "aarch64" ]; then
		ARCH="arm64"
	fi
	sudo mkdir -p /usr/lib/docker/cli-plugins
	sudo curl -L "https://github.com/docker/buildx/releases/download/${BUILDX_VERSION}/buildx-${BUILDX_VERSION}.linux-${ARCH}" -o /usr/lib/docker/cli-plugins/docker-buildx
	sudo chmod +x /usr/lib/docker/cli-plugins/docker-buildx
fi

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Print version
docker-compose --version
echo "Setup complete. Log out and back in to use docker without sudo."
