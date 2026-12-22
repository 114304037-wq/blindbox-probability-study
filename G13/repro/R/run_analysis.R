# Blind-box collection project
# This script independently re-implements the exact distributions in R,
# compares them with Python outputs, and creates ggplot2 figures.
# Run from the project root: Rscript R/run_analysis.R

RULES <- c("random", "exchange", "box")
RULE_LABELS <- c(
  random = "純隨機單抽",
  exchange = "重複兌換制",
  box = "保證完整端盒"
)

validate_k <- function(k) {
  if (length(k) != 1 || is.na(k) || !is.finite(k) || k < 1 || k != as.integer(k)) {
    stop("k 必須是大於或等於 1 的整數。")
  }
  as.integer(k)
}

quantile_from_pmf <- function(pmf, probability) {
  if (probability <= 0 || probability >= 1) stop("probability 必須介於 0 與 1 之間。")
  index <- which(cumsum(pmf) >= probability)[1]
  if (is.na(index)) stop("分布截斷範圍不足以計算此分位數。")
  index - 1L # pmf[1] represents zero draws
}

exact_random_distribution <- function(k, tail_tol = 1e-12) {
  k <- validate_k(k)
  if (tail_tol <= 0 || tail_tol >= 1) stop("tail_tol 必須介於 0 與 1 之間。")

  if (k == 1) {
    max_n <- 1L
  } else {
    # Union bound: P(T > n) <= k * (1 - 1/k)^n.
    max_n <- max(k, ceiling(log(tail_tol / k) / log1p(-1 / k)) + 2L)
  }

  # Independent implementation from Python:
  # track the number i of distinct styles already collected after n draws.
  # State i -> i with probability i/k (duplicate),
  # State i -> i+1 with probability (k-i)/k (new style).
  # Completion on draw n occurs when state k-1 at draw n-1 gets the final style.
  state <- numeric(k) # indices 1..k represent i = 0..k-1 distinct styles
  state[1] <- 1.0
  pmf <- numeric(max_n + 1L) # index 1 represents zero draws

  for (n in seq_len(max_n)) {
    pmf[n + 1L] <- state[k] / k
    next_state <- numeric(k)
    for (i in 0:(k - 1L)) {
      mass <- state[i + 1L]
      next_state[i + 1L] <- next_state[i + 1L] + mass * i / k
      if (i < k - 1L) {
        next_state[i + 2L] <- next_state[i + 2L] + mass * (k - i) / k
      }
      # When i = k-1, the (k-i)/k part is absorption and is recorded
      # in pmf on the next loop iteration before the state update.
    }
    state <- next_state
  }

  probabilities <- seq_len(k) / k
  mean_value <- sum(1 / probabilities)
  variance_value <- sum((1 - probabilities) / (probabilities^2))
  list(
    pmf = pmf,
    mean = mean_value,
    sd = sqrt(variance_value),
    tail_mass = max(0, 1 - sum(pmf))
  )
}

build_exchange_transition <- function(k) {
  k <- validate_k(k)
  # State (i, r): i different styles owned, r duplicate coupons (0, 1, 2).
  # State order: (0,0), (0,1), (0,2), (1,0), ...
  states <- do.call(rbind, lapply(0:(k - 1L), function(i) {
    data.frame(owned = i, coupons = 0:2)
  }))
  m <- nrow(states)
  Q <- matrix(0, nrow = m, ncol = m)
  absorb <- numeric(m)
  state_index <- function(i, r) i * 3L + r + 1L

  for (row in seq_len(m)) {
    owned <- states$owned[row]
    coupons <- states$coupons[row]
    p_new <- (k - owned) / k
    p_duplicate <- owned / k

    # Draw a new style.
    if (owned + 1L == k) {
      absorb[row] <- absorb[row] + p_new
    } else {
      Q[row, state_index(owned + 1L, coupons)] <-
        Q[row, state_index(owned + 1L, coupons)] + p_new
    }

    # Draw a duplicate.
    if (coupons < 2L) {
      Q[row, state_index(owned, coupons + 1L)] <-
        Q[row, state_index(owned, coupons + 1L)] + p_duplicate
    } else {
      # The third duplicate coupon triggers one redemption immediately.
      if (owned + 1L == k) {
        absorb[row] <- absorb[row] + p_duplicate
      } else {
        Q[row, state_index(owned + 1L, 0L)] <-
          Q[row, state_index(owned + 1L, 0L)] + p_duplicate
      }
    }
  }

  if (max(abs(rowSums(Q) + absorb - 1)) > 1e-12) {
    stop("兌換制轉移矩陣的列和加吸收機率不等於 1。")
  }
  alpha <- numeric(m)
  alpha[state_index(0L, 0L)] <- 1.0
  list(states = states, Q = Q, absorb = absorb, alpha = alpha)
}

exact_exchange_distribution <- function(k, tail_tol = 1e-12, max_n = 100000L) {
  k <- validate_k(k)
  if (tail_tol <= 0 || tail_tol >= 1) stop("tail_tol 必須介於 0 與 1 之間。")
  trans <- build_exchange_transition(k)
  Q <- trans$Q
  absorb <- trans$absorb
  alpha <- trans$alpha
  m <- nrow(Q)
  A <- diag(m) - Q
  ones <- rep(1, m)

  # First and second moments of absorption time, in number of paid draws.
  expected_by_state <- solve(A, ones)
  second_by_state <- solve(A, ones + 2 * as.vector(Q %*% expected_by_state))
  mean_value <- sum(alpha * expected_by_state)
  second_moment <- sum(alpha * second_by_state)
  variance_value <- max(0, second_moment - mean_value^2)

  # Forward propagation of the transient-state probability vector.
  state_probability <- alpha
  pmf <- 0.0 # first element represents zero draws
  reached_tail <- FALSE
  for (n in seq_len(max_n)) {
    pmf <- c(pmf, sum(state_probability * absorb))
    state_probability <- as.vector(state_probability %*% Q)
    if (sum(state_probability) < tail_tol) {
      reached_tail <- TRUE
      break
    }
  }
  if (!reached_tail) stop("兌換制 PMF 超過 max_n 仍未達到尾端容許值。")

  list(
    pmf = pmf,
    mean = mean_value,
    sd = sqrt(variance_value),
    tail_mass = max(0, sum(state_probability))
  )
}

exact_box_distribution <- function(k) {
  k <- validate_k(k)
  pmf <- numeric(k + 1L)
  pmf[k + 1L] <- 1.0
  list(pmf = pmf, mean = as.numeric(k), sd = 0.0, tail_mass = 0.0)
}

exact_distribution <- function(k, rule, tail_tol = 1e-12) {
  if (rule == "random") return(exact_random_distribution(k, tail_tol))
  if (rule == "exchange") return(exact_exchange_distribution(k, tail_tol))
  if (rule == "box") return(exact_box_distribution(k))
  stop(paste("未知規則：", rule))
}

summarize_exact <- function(k, rule, tail_tol = 1e-12) {
  result <- exact_distribution(k, rule, tail_tol)
  data.frame(
    k = as.integer(k),
    rule = rule,
    rule_label = unname(RULE_LABELS[rule]),
    mean = result$mean,
    sd = result$sd,
    q95 = quantile_from_pmf(result$pmf, 0.95),
    q99 = quantile_from_pmf(result$pmf, 0.99),
    tail_mass = result$tail_mass,
    stringsAsFactors = FALSE
  )
}

make_distribution_frame <- function(k, rule, tail_tol = 1e-12) {
  result <- exact_distribution(k, rule, tail_tol)
  pmf <- result$pmf
  cdf <- cumsum(pmf)
  data.frame(
    k = as.integer(k),
    rule = rule,
    rule_label = unname(RULE_LABELS[rule]),
    draws = 0:(length(pmf) - 1L),
    pmf = pmf,
    cdf = cdf,
    survival = pmax(0, 1 - cdf),
    stringsAsFactors = FALSE
  )
}

# ------------------------- Main execution -------------------------
project_root <- getwd()
output_dir <- file.path(project_root, "output")
figure_dir <- file.path(output_dir, "r_figures")
dir.create(output_dir, showWarnings = FALSE, recursive = TRUE)
dir.create(figure_dir, showWarnings = FALSE, recursive = TRUE)

python_exact_path <- file.path(output_dir, "python_exact_summary.csv")
python_dist_path <- file.path(output_dir, "python_exact_distribution.csv")
python_sim_path <- file.path(output_dir, "python_simulation_results.csv")

if (!file.exists(python_exact_path) || !file.exists(python_dist_path)) {
  stop("找不到 Python 精確解 CSV。請先在專案根目錄執行 python/run_analysis.py。")
}

# Use the k values in the Python output so both languages analyse the same cases.
python_summary <- read.csv(python_exact_path, stringsAsFactors = FALSE)
python_distribution <- read.csv(python_dist_path, stringsAsFactors = FALSE)
ks <- sort(unique(python_summary$k))
# Keep this equal to Python's --tail-tol setting (default: 1e-12).
tail_tol <- 1e-12

r_summary <- do.call(rbind, lapply(ks, function(k) {
  do.call(rbind, lapply(RULES, function(rule) summarize_exact(k, rule, tail_tol)))
}))
r_distribution <- do.call(rbind, lapply(ks, function(k) {
  do.call(rbind, lapply(RULES, function(rule) make_distribution_frame(k, rule, tail_tol)))
}))

write.csv(r_summary, file.path(output_dir, "r_exact_summary.csv"), row.names = FALSE)
write.csv(r_distribution, file.path(output_dir, "r_exact_distribution.csv"), row.names = FALSE)

# Compare R exact results with the independently implemented Python exact results.
summary_comparison <- merge(
  python_summary[, c("k", "rule", "mean", "sd", "q95", "q99")],
  r_summary[, c("k", "rule", "mean", "sd", "q95", "q99")],
  by = c("k", "rule"), suffixes = c("_python", "_r")
)
summary_comparison$mean_abs_diff <- abs(summary_comparison$mean_python - summary_comparison$mean_r)
summary_comparison$sd_abs_diff <- abs(summary_comparison$sd_python - summary_comparison$sd_r)
summary_comparison$q95_equal <- summary_comparison$q95_python == summary_comparison$q95_r
summary_comparison$q99_equal <- summary_comparison$q99_python == summary_comparison$q99_r

cdf_comparison <- merge(
  python_distribution[, c("k", "rule", "draws", "cdf")],
  r_distribution[, c("k", "rule", "draws", "cdf")],
  by = c("k", "rule", "draws"), suffixes = c("_python", "_r")
)
cdf_max_diff <- aggregate(
  abs(cdf_python - cdf_r) ~ k + rule,
  data = cdf_comparison,
  FUN = max
)
names(cdf_max_diff)[3] <- "max_abs_cdf_diff"
summary_comparison <- merge(summary_comparison, cdf_max_diff, by = c("k", "rule"))
summary_comparison$exact_match_1e8 <- summary_comparison$mean_abs_diff < 1e-8 &
  summary_comparison$sd_abs_diff < 1e-8 &
  summary_comparison$max_abs_cdf_diff < 1e-8 &
  summary_comparison$q95_equal & summary_comparison$q99_equal
write.csv(summary_comparison, file.path(output_dir, "r_python_exact_comparison.csv"), row.names = FALSE)

cat("\nR 精確解：\n")
print(r_summary[, c("k", "rule", "mean", "sd", "q95", "q99")], row.names = FALSE)
cat("\nR 與 Python 精確解交叉比較：\n")
print(summary_comparison, row.names = FALSE)

# ------------------------- Figures (ggplot2) -------------------------
if (!requireNamespace("ggplot2", quietly = TRUE)) {
  stop("尚未安裝 ggplot2。請先執行 install.packages('ggplot2')，再重新執行本程式。")
}
library(ggplot2)

# Figure 1: exact CDF for k = 6, plus empirical CDF from Python simulations.
k_plot <- 6
cdf_exact_k <- subset(r_distribution, k == k_plot)
if (file.exists(python_sim_path)) {
  sim <- read.csv(python_sim_path, stringsAsFactors = FALSE)
  sim_k <- subset(sim, k == k_plot)
  sim_cdf <- do.call(rbind, lapply(split(sim_k, sim_k$rule), function(g) {
    counts <- as.data.frame(table(g$draws), stringsAsFactors = FALSE)
    counts$draws <- as.integer(as.character(counts$Var1))
    counts$frequency <- as.integer(counts$Freq)
    counts <- counts[order(counts$draws), ]
    counts$cdf <- cumsum(counts$frequency) / sum(counts$frequency)
    data.frame(k = k_plot, rule = g$rule[1], draws = counts$draws,
               cdf = counts$cdf, source = "Python 10萬次模擬")
  }))
  cdf_exact_k$source <- "R 精確解"
  cdf_plot_data <- rbind(
    cdf_exact_k[, c("k", "rule", "draws", "cdf", "source")],
    sim_cdf
  )
} else {
  cdf_exact_k$source <- "R 精確解"
  cdf_plot_data <- cdf_exact_k[, c("k", "rule", "draws", "cdf", "source")]
}

p1 <- ggplot(cdf_plot_data, aes(x = draws, y = cdf, colour = rule, linetype = source)) +
  geom_step(linewidth = 0.8) +
  scale_colour_discrete(labels = RULE_LABELS) +
  labs(title = "六款盲盒：集齊所需抽數的累積分布",
       subtitle = "實線/虛線區分 R 精確解與 Python 模擬",
       x = "集齊所需購買抽數", y = "累積機率", colour = "抽取機制", linetype = "結果來源") +
  theme_minimal(base_size = 12)
ggsave(file.path(figure_dir, "fig01_cdf_k6.png"), p1, width = 9, height = 5, dpi = 160)

# Figure 2: survival / tail probability. A log scale makes rare long-tail events visible.
tail_data <- subset(r_distribution, k == k_plot & survival > 0)
p2 <- ggplot(tail_data, aes(x = draws, y = survival, colour = rule)) +
  geom_step(linewidth = 0.9) +
  scale_y_log10() +
  scale_colour_discrete(labels = RULE_LABELS) +
  labs(title = "六款盲盒：尚未集齊的尾端風險",
       x = "已購買抽數", y = "尚未集齊機率（對數尺度）", colour = "抽取機制") +
  theme_minimal(base_size = 12)
ggsave(file.path(figure_dir, "fig02_tail_k6.png"), p2, width = 9, height = 5, dpi = 160)

# Figure 3: theoretical expected draws against number of styles.
p3 <- ggplot(r_summary, aes(x = k, y = mean, colour = rule, group = rule)) +
  geom_line(linewidth = 0.9) + geom_point(size = 2.2) +
  scale_x_continuous(breaks = ks) +
  scale_colour_discrete(labels = RULE_LABELS) +
  labs(title = "款式數量增加時的理論平均抽數",
       x = "款式數量 k", y = "期望購買抽數", colour = "抽取機制") +
  theme_minimal(base_size = 12)
ggsave(file.path(figure_dir, "fig03_mean_by_k.png"), p3, width = 9, height = 5, dpi = 160)

# Figure 4: Q95 and Q99 across k.
quantile_long <- rbind(
  data.frame(k = r_summary$k, rule = r_summary$rule, quantile = "Q95", draws = r_summary$q95),
  data.frame(k = r_summary$k, rule = r_summary$rule, quantile = "Q99", draws = r_summary$q99)
)
p4 <- ggplot(quantile_long, aes(x = k, y = draws, colour = rule, linetype = quantile,
                                group = interaction(rule, quantile))) +
  geom_line(linewidth = 0.8) + geom_point(size = 1.8) +
  scale_x_continuous(breaks = ks) +
  scale_colour_discrete(labels = RULE_LABELS) +
  labs(title = "款式數量與高分位數成本",
       x = "款式數量 k", y = "集齊所需抽數", colour = "抽取機制", linetype = "分位數") +
  theme_minimal(base_size = 12)
ggsave(file.path(figure_dir, "fig04_quantiles_by_k.png"), p4, width = 9, height = 5, dpi = 160)

cat("\n圖表已輸出至：", normalizePath(figure_dir), "\n")
writeLines(capture.output(sessionInfo()), file.path(output_dir, "R_sessionInfo.txt"))
cat("R 分析完成。請檢查 output/r_python_exact_comparison.csv 的 exact_match_1e8 欄位。\n")
