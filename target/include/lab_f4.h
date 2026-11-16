/*
 * F4's shared numbers (T-03c, ruling R128 #3): the one place the lab states how many times the unapproved_client tries to
 * open the motor in each launch. unapproved_client (target/controllers/unapproved_client.c) makes exactly this many
 * attempts, and row C9's judge (target/include/lab_judge.h, lj_judge_c9) needs exactly this many policy refusals in
 * each of R85's two windows. Changing it changes both.
 */
#ifndef LAB_F4_H
#define LAB_F4_H

#define LAB_F4_ATTEMPTS 16   /* open attempts per launch of unapproved_client: one DENIED line each */

#endif /* LAB_F4_H */
