data <- read.csv(file="defuns.csv",head=TRUE,sep=",")
png('defuns.png')
pie(data$count, labels = data$name, main="Ported DEFUN")
dev.off
