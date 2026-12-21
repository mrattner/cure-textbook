"""Reads the logs of ConTeXt builds.

decolor  removes ANSI color codes from a log file, so that it's plain text
check    reports problems that ConTeXt's own checks don't cover; can fail a build
summary  sums up a build in a few lines; never fails a build
"""
