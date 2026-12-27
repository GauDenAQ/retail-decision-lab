# A second implementation using only the public table, the declared plan
# and the summaries to be tested. No Python routines or precomputed deltas.
args <- commandArgs(trailingOnly = TRUE)
root <- if (length(args)) args[[1L]] else "dispatch/evidence"
requireNamespace("jsonlite", quietly = TRUE) || stop("Install jsonlite for R")
read <- function(s) jsonlite::fromJSON(file.path(root, s), simplifyVector=FALSE)
agg <- read("summary.json")
cat(agg$notice, "\n")
seeds <- unlist(read("seeds.json"))
raw <- read.csv(file.path(root, "observations.csv"), stringsAsFactors=FALSE,
                colClasses="character", na.strings="")
cases <- c("absence", "withdrawals", "contraction", "combined")
methods <- c("protect", "value", "incremental", "density", "rebuild", "candidate")
nums <- c("seed","score","gain","contacts","realized","gross","spend","friction",
          "reserve","kept","moved","changed","dropped","added","withdrawn",
          "calls","sms","app","minutes","bound")
stopifnot(length(seeds)==100L, !anyDuplicated(seeds), nrow(raw)==2400L,
          !anyNA(raw), all(nums %in% names(raw)), !anyDuplicated(names(raw)))
for (nm in nums) {
  v <- as.numeric(raw[[nm]])
  stopifnot(all(is.finite(v)), all(v==trunc(v)), all(abs(v)<2^52))
  raw[[nm]] <- v
}
id <- match(raw$seed, seeds) + 100L * (match(raw$scenario, cases)-1L)
k <- match(raw$method,methods)
stopifnot(identical(sort(as.integer(6L*(id-1L)+k)),seq_len(2400L)))
z <- raw[order(id,k),]
stopifnot(with(z, all(
   score == gain - friction,
   realized == gross - spend - friction,
   score <= bound, spend <= reserve, spend >= 0,
   friction == 600*dropped + 200*changed + 50*moved,
   contacts == kept + moved + changed + added,
   contacts == calls + sms + app
)))
# Explicit tie order. Select on plan values, never on outcomes.
start <- seq.int(0L,2394L,6L)
best <- function(n) vapply(start, function(j) j + which.max(z$score[j+seq_len(n)]),integer(1))
w <- best(5L)
stopifnot(all(z$reference == rep(z$method[w],each=6)),
          all(z$recommendation == rep(z$method[best(6L)],each=6)))
trial <- z[start+6L,]
ref <- z[w,]
effect <- trial$realized - ref$realized
plan <- trial$score - ref$score
fee <- trial$friction - ref$friction
check <- function(a,b){
  if (!isTRUE(all.equal(unname(as.numeric(a)),unname(as.numeric(b)), tolerance=1e-10)))
    stop(sprintf("Mismatch in %s", deparse(substitute(a))))
}
describe <- function(d,out){
  check(length(d), out$n)
  check(sum(d>0), out$wins)
  check(sum(d==0), out$ties)
  check(sum(d<0), out$losses)
  check(mean(d), out$mean)
  check(quantile(d,.1, type=7), out$p10)
  check(median(d), out$median)
  check(min(d), out$lowest)
  check(max(d), out$highest)
}
for (case in cases){
  ix <- trial$scenario==case
  g <- agg$statistics$scenarios[[case]]
  describe(effect[ix],g$delta)
  describe(plan[ix],g$plan)
  check((trial$seed)[ix & plan>0 & effect<0], unlist(g$reversed))
  check(mean(effect[ix]+fee[ix]), g$free)
  check(mean(effect[ix]-fee[ix]), g$double)
  gap <- trial$bound[ix] - trial$score[ix]
  check(mean(gap), g$average_gap)
  check(max(gap), g$max_gap)
  check(sum(gap==0), g$reached)
  for (m in methods){
    block <- z[z$scenario==case & z$method==m,]
    indicators <- g$indicators[[m]]
    for (i in names(indicators)) check(mean(block[[i]]),indicators[[i]])
    if (m!="candidate") {
      describe(trial$realized[ix]-block$realized,g$vs[[m]])
      freq <- g$references[[m]]
      check(sum(ref$method[ix]==m), if (is.null(freq)) 0 else freq)
    }
  }
}
d <- rowMeans(matrix(effect,nrow=100L,ncol=4L))
a <- agg$statistics$primary
describe(d,a)
t <- t.test(d,alternative="two.sided",mu=0,conf.level=.95)
check(sd(d), a$sd)
check(t$conf.int,unlist(a$ci95))
check(t$p.value,a$p_two_sided)
check(seeds[which.min(d)],agg$statistics$worst_seed)
check(seeds[which.max(d)],agg$statistics$best_seed)
cat("OK. All 2400 rows, pre-outcome selection and cluster summaries.\n")
print(t)
# Exploratory only. Sampling the 400 rows independently would break pairing.
set.seed(3601L,kind="Mersenne-Twister",normal.kind="Inversion",sample.kind="Rejection")
b <- colMeans(matrix(sample(d,2000000L,replace=TRUE),nrow=100L))
cat("Exploratory 20000 cluster bootstrap percentile interval\n")
print(quantile(b,c(.025,.975),type=7))
cat("Mean leaving out one portfolio at a time, minimum and maximum\n")
print(range((sum(d)-d)/99))
