import { z } from "zod";

/** Password validation schema matching backend rules */
export const passwordSchema = z
  .string()
  .min(8, "Password must be at least 8 characters")
  .regex(
    /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$/,
    "Password must contain an uppercase letter, lowercase letter, and a number"
  );

/** Login schema */
export const loginSchema = z.object({
  email: z.string().email("Invalid email address"),
  password: z.string().min(1, "Password is required"),
});

/** Student registration schema */
export const studentRegisterSchema = z
  .object({
    fullName: z.string().min(2, "Name must be at least 2 characters"),
    email: z.string().email("Invalid email address"),
    password: passwordSchema,
    confirmPassword: z.string(),
    rollNumber: z.string().min(2, "Roll number is required"),
    department: z.string().min(2, "Department is required"),
    degree: z.string().default("B.Tech"),
    batchYear: z.coerce.number().min(2000).max(2100),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

/** Company registration schema */
export const companyRegisterSchema = z
  .object({
    fullName: z.string().min(2, "Name must be at least 2 characters"),
    email: z.string().email("Invalid email address"),
    password: passwordSchema,
    confirmPassword: z.string(),
    companyName: z.string().min(2, "Company name is required"),
    website: z.string().url("Must be a valid URL (https://...)"),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });
