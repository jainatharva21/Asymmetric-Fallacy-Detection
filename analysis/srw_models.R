# Table 3: probit mixed models of flagging, without and with effects that vary by topic.
# Run analysis/srw_checks.py first; it writes the input file.
library(lme4)
a <- read.csv('analysis/srw_glmm_input.csv')
a$FG <- a$F * a$G
for (v in c('pair_id', 'candidate_id', 'fallacy_type', 'model_id')) a[[v]] <- factor(a[[v]])
ctl <- glmerControl(optimizer = 'bobyqa', optCtrl = list(maxfun = 2e5))
show_fit <- function(fit, name) {
  k <- summary(fit)$coefficients[c('F', 'G', 'F:G', 'S'), ]
  cat('\n', name, '\n')
  print(round(cbind(estimate = k[, 1], low = k[, 1] - 1.96 * k[, 2], high = k[, 1] + 1.96 * k[, 2], p = k[, 4]), 3))
}
show_fit(glmer(flag ~ F * G + S + model_id + (1 | pair_id) + (1 | candidate_id) + (1 | fallacy_type),
               a, family = binomial('probit'), control = ctl), 'Intercepts only')
show_fit(glmer(flag ~ F * G + S + model_id + (1 | pair_id) + (1 + G + FG || candidate_id) + (1 | fallacy_type),
               a, family = binomial('probit'), control = ctl), 'Topic slopes')
