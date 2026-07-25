#!/bin/bash

# provision-project.sh - sets up a new project workspace by copying a
# template directory into place and writing a small config/log file.
#
# Usage: ./provision-project.sh <project name> <source template dir>
#
# NOTE: this script has several real, intentional bugs. Your job (see
# README.md) is to find each one and fix it.

BASE_DIR=./demo-projects
PROJECT_NAME=$1
SOURCE_DIR=$2
PROJECT_DIR=$BASE_DIR/$PROJECT_NAME
TMP_STAGE=/tmp/provision-stage-$PROJECT_NAME

echo "Provisioning project: $PROJECT_NAME"

mkdir $TMP_STAGE
cp -r $SOURCE_DIR/* $TMP_STAGE

mkdir $PROJECT_DIR
cp -r $TMP_STAGE/* $PROJECT_DIR

echo "name=$PROJECT_NAME" > $PROJECT_DIR/project.conf
echo "created=$(date)" >> $PROJECT_DIR/project.conf
echo "provisioned by $(whoami)" >> $PROJECT_DIR/setup.log

rm -rf $TMP_STAGE

echo "Project $PROJECT_NAME provisioned at $PROJECT_DIR"
