#!/bin/sh
cd /cypress
npm install --legacy-peer-deps
cd /
NO_COLOR=1 cypress run
