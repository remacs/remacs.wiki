#!/usr/bin/env Rscript
data <- read.csv(file="ported_defuns.csv",head=TRUE,sep=",")
png('ported_defuns.png')
pie(data$count, labels = data$name, main="Ported DEFUN")
data <- read.csv(file="remaining_defuns.csv",head=TRUE,sep=",")
png('remaining_defuns.png')
pie(data$count, labels = paste(data$name, as.character(data$count)), main="Remaining DEFUN")
