--
-- PostgreSQL database dump
--

-- Dumped from database version 14.17 (Debian 14.17-1.pgdg120+1)
-- Dumped by pg_dump version 14.17 (Debian 14.17-1.pgdg120+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

ALTER TABLE ONLY public.django_admin_log DROP CONSTRAINT django_admin_log_user_id_c564eba6_fk_auth_user_id;
ALTER TABLE ONLY public.django_admin_log DROP CONSTRAINT django_admin_log_content_type_id_c4bce8eb_fk_django_co;
ALTER TABLE ONLY public.calendario_smartworkingchange DROP CONSTRAINT calendario_smartwork_employee_id_5299d17d_fk_calendari;
ALTER TABLE ONLY public.calendario_smartworkingschedule DROP CONSTRAINT calendario_smartwork_employee_id_4efbeb60_fk_calendari;
ALTER TABLE ONLY public.calendario_saldoore DROP CONSTRAINT calendario_saldoore_employee_id_23edd336_fk_calendari;
ALTER TABLE ONLY public.calendario_permessirichiesta DROP CONSTRAINT calendario_permessir_employee_id_c82059a0_fk_calendari;
ALTER TABLE ONLY public.calendario_employee DROP CONSTRAINT calendario_employee_user_id_0bc172a8_fk_auth_user_id;
ALTER TABLE ONLY public.auth_user_user_permissions DROP CONSTRAINT auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id;
ALTER TABLE ONLY public.auth_user_user_permissions DROP CONSTRAINT auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm;
ALTER TABLE ONLY public.auth_user_groups DROP CONSTRAINT auth_user_groups_user_id_6a12ed8b_fk_auth_user_id;
ALTER TABLE ONLY public.auth_user_groups DROP CONSTRAINT auth_user_groups_group_id_97559544_fk_auth_group_id;
ALTER TABLE ONLY public.auth_permission DROP CONSTRAINT auth_permission_content_type_id_2f476e4b_fk_django_co;
ALTER TABLE ONLY public.auth_group_permissions DROP CONSTRAINT auth_group_permissions_group_id_b120cbf9_fk_auth_group_id;
ALTER TABLE ONLY public.auth_group_permissions DROP CONSTRAINT auth_group_permissio_permission_id_84c5c92e_fk_auth_perm;
DROP INDEX public.django_session_session_key_c0390e0f_like;
DROP INDEX public.django_session_expire_date_a5c62663;
DROP INDEX public.django_admin_log_user_id_c564eba6;
DROP INDEX public.django_admin_log_content_type_id_c4bce8eb;
DROP INDEX public.calendario_smartworkingchange_employee_id_5299d17d;
DROP INDEX public.calendario_saldoore_employee_id_23edd336;
DROP INDEX public.calendario_permessirichiesta_employee_id_c82059a0;
DROP INDEX public.auth_user_username_6821ab7c_like;
DROP INDEX public.auth_user_user_permissions_user_id_a95ead1b;
DROP INDEX public.auth_user_user_permissions_permission_id_1fbb5f2c;
DROP INDEX public.auth_user_groups_user_id_6a12ed8b;
DROP INDEX public.auth_user_groups_group_id_97559544;
DROP INDEX public.auth_permission_content_type_id_2f476e4b;
DROP INDEX public.auth_group_permissions_permission_id_84c5c92e;
DROP INDEX public.auth_group_permissions_group_id_b120cbf9;
DROP INDEX public.auth_group_name_a6ea08ec_like;
ALTER TABLE ONLY public.django_session DROP CONSTRAINT django_session_pkey;
ALTER TABLE ONLY public.django_migrations DROP CONSTRAINT django_migrations_pkey;
ALTER TABLE ONLY public.django_content_type DROP CONSTRAINT django_content_type_pkey;
ALTER TABLE ONLY public.django_content_type DROP CONSTRAINT django_content_type_app_label_model_76bd3d3b_uniq;
ALTER TABLE ONLY public.django_admin_log DROP CONSTRAINT django_admin_log_pkey;
ALTER TABLE ONLY public.calendario_smartworkingschedule DROP CONSTRAINT calendario_smartworkingschedule_pkey;
ALTER TABLE ONLY public.calendario_smartworkingschedule DROP CONSTRAINT calendario_smartworkingschedule_employee_id_key;
ALTER TABLE ONLY public.calendario_smartworkingchange DROP CONSTRAINT calendario_smartworkingchange_pkey;
ALTER TABLE ONLY public.calendario_smartworkingchange DROP CONSTRAINT calendario_smartworkingchange_employee_id_date_c6d0be94_uniq;
ALTER TABLE ONLY public.calendario_saldoore DROP CONSTRAINT calendario_saldoore_pkey;
ALTER TABLE ONLY public.calendario_saldoore DROP CONSTRAINT calendario_saldoore_employee_id_data_riferim_b731eb5b_uniq;
ALTER TABLE ONLY public.calendario_permessirichiesta DROP CONSTRAINT calendario_permessirichiesta_pkey;
ALTER TABLE ONLY public.calendario_festivita DROP CONSTRAINT calendario_festivita_pkey;
ALTER TABLE ONLY public.calendario_employee DROP CONSTRAINT calendario_employee_user_id_key;
ALTER TABLE ONLY public.calendario_employee DROP CONSTRAINT calendario_employee_pkey;
ALTER TABLE ONLY public.auth_user DROP CONSTRAINT auth_user_username_key;
ALTER TABLE ONLY public.auth_user_user_permissions DROP CONSTRAINT auth_user_user_permissions_user_id_permission_id_14a6b632_uniq;
ALTER TABLE ONLY public.auth_user_user_permissions DROP CONSTRAINT auth_user_user_permissions_pkey;
ALTER TABLE ONLY public.auth_user DROP CONSTRAINT auth_user_pkey;
ALTER TABLE ONLY public.auth_user_groups DROP CONSTRAINT auth_user_groups_user_id_group_id_94350c0c_uniq;
ALTER TABLE ONLY public.auth_user_groups DROP CONSTRAINT auth_user_groups_pkey;
ALTER TABLE ONLY public.auth_permission DROP CONSTRAINT auth_permission_pkey;
ALTER TABLE ONLY public.auth_permission DROP CONSTRAINT auth_permission_content_type_id_codename_01ab375a_uniq;
ALTER TABLE ONLY public.auth_group DROP CONSTRAINT auth_group_pkey;
ALTER TABLE ONLY public.auth_group_permissions DROP CONSTRAINT auth_group_permissions_pkey;
ALTER TABLE ONLY public.auth_group_permissions DROP CONSTRAINT auth_group_permissions_group_id_permission_id_0cd325b0_uniq;
ALTER TABLE ONLY public.auth_group DROP CONSTRAINT auth_group_name_key;
DROP TABLE public.django_session;
DROP TABLE public.django_migrations;
DROP TABLE public.django_content_type;
DROP TABLE public.django_admin_log;
DROP TABLE public.calendario_smartworkingschedule;
DROP TABLE public.calendario_smartworkingchange;
DROP TABLE public.calendario_saldoore;
DROP TABLE public.calendario_permessirichiesta;
DROP TABLE public.calendario_festivita;
DROP TABLE public.calendario_employee;
DROP TABLE public.auth_user_user_permissions;
DROP TABLE public.auth_user_groups;
DROP TABLE public.auth_user;
DROP TABLE public.auth_permission;
DROP TABLE public.auth_group_permissions;
DROP TABLE public.auth_group;
SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: auth_group; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.auth_group (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


ALTER TABLE public.auth_group OWNER TO ricca;

--
-- Name: auth_group_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.auth_group ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_group_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_group_permissions; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.auth_group_permissions (
    id bigint NOT NULL,
    group_id integer NOT NULL,
    permission_id integer NOT NULL
);


ALTER TABLE public.auth_group_permissions OWNER TO ricca;

--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.auth_group_permissions ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_group_permissions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_permission; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.auth_permission (
    id integer NOT NULL,
    name character varying(255) NOT NULL,
    content_type_id integer NOT NULL,
    codename character varying(100) NOT NULL
);


ALTER TABLE public.auth_permission OWNER TO ricca;

--
-- Name: auth_permission_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.auth_permission ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_permission_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_user; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.auth_user (
    id integer NOT NULL,
    password character varying(128) NOT NULL,
    last_login timestamp with time zone,
    is_superuser boolean NOT NULL,
    username character varying(150) NOT NULL,
    first_name character varying(150) NOT NULL,
    last_name character varying(150) NOT NULL,
    email character varying(254) NOT NULL,
    is_staff boolean NOT NULL,
    is_active boolean NOT NULL,
    date_joined timestamp with time zone NOT NULL
);


ALTER TABLE public.auth_user OWNER TO ricca;

--
-- Name: auth_user_groups; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.auth_user_groups (
    id bigint NOT NULL,
    user_id integer NOT NULL,
    group_id integer NOT NULL
);


ALTER TABLE public.auth_user_groups OWNER TO ricca;

--
-- Name: auth_user_groups_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.auth_user_groups ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_user_groups_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_user_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.auth_user ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_user_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_user_user_permissions; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.auth_user_user_permissions (
    id bigint NOT NULL,
    user_id integer NOT NULL,
    permission_id integer NOT NULL
);


ALTER TABLE public.auth_user_user_permissions OWNER TO ricca;

--
-- Name: auth_user_user_permissions_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.auth_user_user_permissions ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_user_user_permissions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: calendario_employee; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.calendario_employee (
    id bigint NOT NULL,
    data_assunzione date,
    note_dipendente character varying(50) NOT NULL,
    orario_inizio_mattina time without time zone NOT NULL,
    orario_fine_mattina time without time zone NOT NULL,
    orario_inizio_pom time without time zone NOT NULL,
    orario_fine_pom time without time zone NOT NULL,
    user_id integer NOT NULL,
    dipendente_cons boolean NOT NULL,
    percentuale_part_time numeric(5,2) NOT NULL
);


ALTER TABLE public.calendario_employee OWNER TO ricca;

--
-- Name: calendario_employee_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.calendario_employee ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.calendario_employee_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: calendario_festivita; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.calendario_festivita (
    id bigint NOT NULL,
    nome character varying(100) NOT NULL,
    data date NOT NULL,
    ricorrente boolean NOT NULL
);


ALTER TABLE public.calendario_festivita OWNER TO ricca;

--
-- Name: calendario_festivita_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.calendario_festivita ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.calendario_festivita_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: calendario_permessirichiesta; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.calendario_permessirichiesta (
    id bigint NOT NULL,
    date date NOT NULL,
    ora_inizio time without time zone NOT NULL,
    ora_fine time without time zone NOT NULL,
    hours numeric(5,2) NOT NULL,
    leave_type character varying(13) NOT NULL,
    note text NOT NULL,
    employee_id bigint NOT NULL
);


ALTER TABLE public.calendario_permessirichiesta OWNER TO ricca;

--
-- Name: calendario_permessirichiesta_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.calendario_permessirichiesta ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.calendario_permessirichiesta_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: calendario_saldoore; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.calendario_saldoore (
    id bigint NOT NULL,
    data_riferimento date NOT NULL,
    tipo character varying(10) NOT NULL,
    ore numeric(10,7) NOT NULL,
    ore_godute numeric(10,7) NOT NULL,
    origine character varying(20) NOT NULL,
    employee_id bigint NOT NULL
);


ALTER TABLE public.calendario_saldoore OWNER TO ricca;

--
-- Name: calendario_saldoore_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.calendario_saldoore ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.calendario_saldoore_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: calendario_smartworkingchange; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.calendario_smartworkingchange (
    id bigint NOT NULL,
    date date NOT NULL,
    smartworking character varying(15) NOT NULL,
    employee_id bigint NOT NULL
);


ALTER TABLE public.calendario_smartworkingchange OWNER TO ricca;

--
-- Name: calendario_smartworkingchange_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.calendario_smartworkingchange ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.calendario_smartworkingchange_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: calendario_smartworkingschedule; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.calendario_smartworkingschedule (
    id bigint NOT NULL,
    "lunedì" character varying(15) NOT NULL,
    "martedì" character varying(15) NOT NULL,
    "mercoledì" character varying(15) NOT NULL,
    "giovedì" character varying(15) NOT NULL,
    "venerdì" character varying(15) NOT NULL,
    employee_id bigint NOT NULL
);


ALTER TABLE public.calendario_smartworkingschedule OWNER TO ricca;

--
-- Name: calendario_smartworkingschedule_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.calendario_smartworkingschedule ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.calendario_smartworkingschedule_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_admin_log; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.django_admin_log (
    id integer NOT NULL,
    action_time timestamp with time zone NOT NULL,
    object_id text,
    object_repr character varying(200) NOT NULL,
    action_flag smallint NOT NULL,
    change_message text NOT NULL,
    content_type_id integer,
    user_id integer NOT NULL,
    CONSTRAINT django_admin_log_action_flag_check CHECK ((action_flag >= 0))
);


ALTER TABLE public.django_admin_log OWNER TO ricca;

--
-- Name: django_admin_log_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.django_admin_log ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.django_admin_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_content_type; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.django_content_type (
    id integer NOT NULL,
    app_label character varying(100) NOT NULL,
    model character varying(100) NOT NULL
);


ALTER TABLE public.django_content_type OWNER TO ricca;

--
-- Name: django_content_type_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.django_content_type ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.django_content_type_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_migrations; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.django_migrations (
    id bigint NOT NULL,
    app character varying(255) NOT NULL,
    name character varying(255) NOT NULL,
    applied timestamp with time zone NOT NULL
);


ALTER TABLE public.django_migrations OWNER TO ricca;

--
-- Name: django_migrations_id_seq; Type: SEQUENCE; Schema: public; Owner: ricca
--

ALTER TABLE public.django_migrations ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.django_migrations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_session; Type: TABLE; Schema: public; Owner: ricca
--

CREATE TABLE public.django_session (
    session_key character varying(40) NOT NULL,
    session_data text NOT NULL,
    expire_date timestamp with time zone NOT NULL
);


ALTER TABLE public.django_session OWNER TO ricca;

--
-- Data for Name: auth_group; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.auth_group (id, name) FROM stdin;
\.


--
-- Data for Name: auth_group_permissions; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.auth_group_permissions (id, group_id, permission_id) FROM stdin;
\.


--
-- Data for Name: auth_permission; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.auth_permission (id, name, content_type_id, codename) FROM stdin;
1	Can add log entry	1	add_logentry
2	Can change log entry	1	change_logentry
3	Can delete log entry	1	delete_logentry
4	Can view log entry	1	view_logentry
5	Can add permission	2	add_permission
6	Can change permission	2	change_permission
7	Can delete permission	2	delete_permission
8	Can view permission	2	view_permission
9	Can add group	3	add_group
10	Can change group	3	change_group
11	Can delete group	3	delete_group
12	Can view group	3	view_group
13	Can add user	4	add_user
14	Can change user	4	change_user
15	Can delete user	4	delete_user
16	Can view user	4	view_user
17	Can add content type	5	add_contenttype
18	Can change content type	5	change_contenttype
19	Can delete content type	5	delete_contenttype
20	Can view content type	5	view_contenttype
21	Can add session	6	add_session
22	Can change session	6	change_session
23	Can delete session	6	delete_session
24	Can view session	6	view_session
25	Can add employee	7	add_employee
26	Can change employee	7	change_employee
27	Can delete employee	7	delete_employee
28	Can view employee	7	view_employee
29	Can add festivita	8	add_festivita
30	Can change festivita	8	change_festivita
31	Can delete festivita	8	delete_festivita
32	Can view festivita	8	view_festivita
33	Can add smart working schedule	9	add_smartworkingschedule
34	Can change smart working schedule	9	change_smartworkingschedule
35	Can delete smart working schedule	9	delete_smartworkingschedule
36	Can view smart working schedule	9	view_smartworkingschedule
37	Can add permessi richiesta	10	add_permessirichiesta
38	Can change permessi richiesta	10	change_permessirichiesta
39	Can delete permessi richiesta	10	delete_permessirichiesta
40	Can view permessi richiesta	10	view_permessirichiesta
41	Can add smart working change	11	add_smartworkingchange
42	Can change smart working change	11	change_smartworkingchange
43	Can delete smart working change	11	delete_smartworkingchange
44	Can view smart working change	11	view_smartworkingchange
45	Can add saldo ore	12	add_saldoore
46	Can change saldo ore	12	change_saldoore
47	Can delete saldo ore	12	delete_saldoore
48	Can view saldo ore	12	view_saldoore
\.


--
-- Data for Name: auth_user; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.auth_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined) FROM stdin;
\.


--
-- Data for Name: auth_user_groups; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.auth_user_groups (id, user_id, group_id) FROM stdin;
\.


--
-- Data for Name: auth_user_user_permissions; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.auth_user_user_permissions (id, user_id, permission_id) FROM stdin;
\.


--
-- Data for Name: calendario_employee; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.calendario_employee (id, data_assunzione, note_dipendente, orario_inizio_mattina, orario_fine_mattina, orario_inizio_pom, orario_fine_pom, user_id, dipendente_cons, percentuale_part_time) FROM stdin;
\.


--
-- Data for Name: calendario_festivita; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.calendario_festivita (id, nome, data, ricorrente) FROM stdin;
\.


--
-- Data for Name: calendario_permessirichiesta; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.calendario_permessirichiesta (id, date, ora_inizio, ora_fine, hours, leave_type, note, employee_id) FROM stdin;
\.


--
-- Data for Name: calendario_saldoore; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.calendario_saldoore (id, data_riferimento, tipo, ore, ore_godute, origine, employee_id) FROM stdin;
\.


--
-- Data for Name: calendario_smartworkingchange; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.calendario_smartworkingchange (id, date, smartworking, employee_id) FROM stdin;
\.


--
-- Data for Name: calendario_smartworkingschedule; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.calendario_smartworkingschedule (id, "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", employee_id) FROM stdin;
\.


--
-- Data for Name: django_admin_log; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.django_admin_log (id, action_time, object_id, object_repr, action_flag, change_message, content_type_id, user_id) FROM stdin;
\.


--
-- Data for Name: django_content_type; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.django_content_type (id, app_label, model) FROM stdin;
1	admin	logentry
2	auth	permission
3	auth	group
4	auth	user
5	contenttypes	contenttype
6	sessions	session
7	calendario	employee
8	calendario	festivita
9	calendario	smartworkingschedule
10	calendario	permessirichiesta
11	calendario	smartworkingchange
12	calendario	saldoore
\.


--
-- Data for Name: django_migrations; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.django_migrations (id, app, name, applied) FROM stdin;
1	contenttypes	0001_initial	2025-06-23 08:04:21.927787+00
2	auth	0001_initial	2025-06-23 08:04:22.032406+00
3	admin	0001_initial	2025-06-23 08:04:22.065463+00
4	admin	0002_logentry_remove_auto_add	2025-06-23 08:04:22.072787+00
5	admin	0003_logentry_add_action_flag_choices	2025-06-23 08:04:22.079609+00
6	contenttypes	0002_remove_content_type_name	2025-06-23 08:04:22.09156+00
7	auth	0002_alter_permission_name_max_length	2025-06-23 08:04:22.098547+00
8	auth	0003_alter_user_email_max_length	2025-06-23 08:04:22.104758+00
9	auth	0004_alter_user_username_opts	2025-06-23 08:04:22.110684+00
10	auth	0005_alter_user_last_login_null	2025-06-23 08:04:22.116687+00
11	auth	0006_require_contenttypes_0002	2025-06-23 08:04:22.119714+00
12	auth	0007_alter_validators_add_error_messages	2025-06-23 08:04:22.126308+00
13	auth	0008_alter_user_username_max_length	2025-06-23 08:04:22.138648+00
14	auth	0009_alter_user_last_name_max_length	2025-06-23 08:04:22.145214+00
15	auth	0010_alter_group_name_max_length	2025-06-23 08:04:22.151912+00
16	auth	0011_update_proxy_permissions	2025-06-23 08:04:22.159192+00
17	auth	0012_alter_user_first_name_max_length	2025-06-23 08:04:22.166491+00
18	calendario	0001_initial	2025-06-23 08:04:22.269641+00
19	calendario	0002_employee_dipendente_cons	2025-06-23 08:04:22.279327+00
20	calendario	0003_alter_employee_options	2025-06-23 08:04:22.286286+00
21	calendario	0004_alter_employee_options	2025-06-23 08:04:22.29287+00
22	calendario	0005_employee_percentuale_part_time	2025-06-23 08:04:22.300226+00
23	sessions	0001_initial	2025-06-23 08:04:22.320996+00
\.


--
-- Data for Name: django_session; Type: TABLE DATA; Schema: public; Owner: ricca
--

COPY public.django_session (session_key, session_data, expire_date) FROM stdin;
\.


--
-- Name: auth_group_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.auth_group_id_seq', 1, false);


--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.auth_group_permissions_id_seq', 1, false);


--
-- Name: auth_permission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.auth_permission_id_seq', 48, true);


--
-- Name: auth_user_groups_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.auth_user_groups_id_seq', 1, false);


--
-- Name: auth_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.auth_user_id_seq', 1, false);


--
-- Name: auth_user_user_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.auth_user_user_permissions_id_seq', 1, false);


--
-- Name: calendario_employee_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.calendario_employee_id_seq', 1, false);


--
-- Name: calendario_festivita_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.calendario_festivita_id_seq', 1, false);


--
-- Name: calendario_permessirichiesta_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.calendario_permessirichiesta_id_seq', 1, false);


--
-- Name: calendario_saldoore_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.calendario_saldoore_id_seq', 1, false);


--
-- Name: calendario_smartworkingchange_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.calendario_smartworkingchange_id_seq', 1, false);


--
-- Name: calendario_smartworkingschedule_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.calendario_smartworkingschedule_id_seq', 1, false);


--
-- Name: django_admin_log_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.django_admin_log_id_seq', 1, false);


--
-- Name: django_content_type_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.django_content_type_id_seq', 12, true);


--
-- Name: django_migrations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: ricca
--

SELECT pg_catalog.setval('public.django_migrations_id_seq', 23, true);


--
-- Name: auth_group auth_group_name_key; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_name_key UNIQUE (name);


--
-- Name: auth_group_permissions auth_group_permissions_group_id_permission_id_0cd325b0_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_permission_id_0cd325b0_uniq UNIQUE (group_id, permission_id);


--
-- Name: auth_group_permissions auth_group_permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_pkey PRIMARY KEY (id);


--
-- Name: auth_group auth_group_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_pkey PRIMARY KEY (id);


--
-- Name: auth_permission auth_permission_content_type_id_codename_01ab375a_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_codename_01ab375a_uniq UNIQUE (content_type_id, codename);


--
-- Name: auth_permission auth_permission_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_pkey PRIMARY KEY (id);


--
-- Name: auth_user_groups auth_user_groups_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_pkey PRIMARY KEY (id);


--
-- Name: auth_user_groups auth_user_groups_user_id_group_id_94350c0c_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_user_id_group_id_94350c0c_uniq UNIQUE (user_id, group_id);


--
-- Name: auth_user auth_user_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user
    ADD CONSTRAINT auth_user_pkey PRIMARY KEY (id);


--
-- Name: auth_user_user_permissions auth_user_user_permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permissions_pkey PRIMARY KEY (id);


--
-- Name: auth_user_user_permissions auth_user_user_permissions_user_id_permission_id_14a6b632_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permissions_user_id_permission_id_14a6b632_uniq UNIQUE (user_id, permission_id);


--
-- Name: auth_user auth_user_username_key; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user
    ADD CONSTRAINT auth_user_username_key UNIQUE (username);


--
-- Name: calendario_employee calendario_employee_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_employee
    ADD CONSTRAINT calendario_employee_pkey PRIMARY KEY (id);


--
-- Name: calendario_employee calendario_employee_user_id_key; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_employee
    ADD CONSTRAINT calendario_employee_user_id_key UNIQUE (user_id);


--
-- Name: calendario_festivita calendario_festivita_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_festivita
    ADD CONSTRAINT calendario_festivita_pkey PRIMARY KEY (id);


--
-- Name: calendario_permessirichiesta calendario_permessirichiesta_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_permessirichiesta
    ADD CONSTRAINT calendario_permessirichiesta_pkey PRIMARY KEY (id);


--
-- Name: calendario_saldoore calendario_saldoore_employee_id_data_riferim_b731eb5b_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_saldoore
    ADD CONSTRAINT calendario_saldoore_employee_id_data_riferim_b731eb5b_uniq UNIQUE (employee_id, data_riferimento, tipo);


--
-- Name: calendario_saldoore calendario_saldoore_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_saldoore
    ADD CONSTRAINT calendario_saldoore_pkey PRIMARY KEY (id);


--
-- Name: calendario_smartworkingchange calendario_smartworkingchange_employee_id_date_c6d0be94_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_smartworkingchange
    ADD CONSTRAINT calendario_smartworkingchange_employee_id_date_c6d0be94_uniq UNIQUE (employee_id, date);


--
-- Name: calendario_smartworkingchange calendario_smartworkingchange_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_smartworkingchange
    ADD CONSTRAINT calendario_smartworkingchange_pkey PRIMARY KEY (id);


--
-- Name: calendario_smartworkingschedule calendario_smartworkingschedule_employee_id_key; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_smartworkingschedule
    ADD CONSTRAINT calendario_smartworkingschedule_employee_id_key UNIQUE (employee_id);


--
-- Name: calendario_smartworkingschedule calendario_smartworkingschedule_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_smartworkingschedule
    ADD CONSTRAINT calendario_smartworkingschedule_pkey PRIMARY KEY (id);


--
-- Name: django_admin_log django_admin_log_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_pkey PRIMARY KEY (id);


--
-- Name: django_content_type django_content_type_app_label_model_76bd3d3b_uniq; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_app_label_model_76bd3d3b_uniq UNIQUE (app_label, model);


--
-- Name: django_content_type django_content_type_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_pkey PRIMARY KEY (id);


--
-- Name: django_migrations django_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_migrations
    ADD CONSTRAINT django_migrations_pkey PRIMARY KEY (id);


--
-- Name: django_session django_session_pkey; Type: CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_session
    ADD CONSTRAINT django_session_pkey PRIMARY KEY (session_key);


--
-- Name: auth_group_name_a6ea08ec_like; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_group_name_a6ea08ec_like ON public.auth_group USING btree (name varchar_pattern_ops);


--
-- Name: auth_group_permissions_group_id_b120cbf9; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_group_permissions_group_id_b120cbf9 ON public.auth_group_permissions USING btree (group_id);


--
-- Name: auth_group_permissions_permission_id_84c5c92e; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_group_permissions_permission_id_84c5c92e ON public.auth_group_permissions USING btree (permission_id);


--
-- Name: auth_permission_content_type_id_2f476e4b; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_permission_content_type_id_2f476e4b ON public.auth_permission USING btree (content_type_id);


--
-- Name: auth_user_groups_group_id_97559544; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_user_groups_group_id_97559544 ON public.auth_user_groups USING btree (group_id);


--
-- Name: auth_user_groups_user_id_6a12ed8b; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_user_groups_user_id_6a12ed8b ON public.auth_user_groups USING btree (user_id);


--
-- Name: auth_user_user_permissions_permission_id_1fbb5f2c; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_user_user_permissions_permission_id_1fbb5f2c ON public.auth_user_user_permissions USING btree (permission_id);


--
-- Name: auth_user_user_permissions_user_id_a95ead1b; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_user_user_permissions_user_id_a95ead1b ON public.auth_user_user_permissions USING btree (user_id);


--
-- Name: auth_user_username_6821ab7c_like; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX auth_user_username_6821ab7c_like ON public.auth_user USING btree (username varchar_pattern_ops);


--
-- Name: calendario_permessirichiesta_employee_id_c82059a0; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX calendario_permessirichiesta_employee_id_c82059a0 ON public.calendario_permessirichiesta USING btree (employee_id);


--
-- Name: calendario_saldoore_employee_id_23edd336; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX calendario_saldoore_employee_id_23edd336 ON public.calendario_saldoore USING btree (employee_id);


--
-- Name: calendario_smartworkingchange_employee_id_5299d17d; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX calendario_smartworkingchange_employee_id_5299d17d ON public.calendario_smartworkingchange USING btree (employee_id);


--
-- Name: django_admin_log_content_type_id_c4bce8eb; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX django_admin_log_content_type_id_c4bce8eb ON public.django_admin_log USING btree (content_type_id);


--
-- Name: django_admin_log_user_id_c564eba6; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX django_admin_log_user_id_c564eba6 ON public.django_admin_log USING btree (user_id);


--
-- Name: django_session_expire_date_a5c62663; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX django_session_expire_date_a5c62663 ON public.django_session USING btree (expire_date);


--
-- Name: django_session_session_key_c0390e0f_like; Type: INDEX; Schema: public; Owner: ricca
--

CREATE INDEX django_session_session_key_c0390e0f_like ON public.django_session USING btree (session_key varchar_pattern_ops);


--
-- Name: auth_group_permissions auth_group_permissio_permission_id_84c5c92e_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissio_permission_id_84c5c92e_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissions_group_id_b120cbf9_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_b120cbf9_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_permission auth_permission_content_type_id_2f476e4b_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_2f476e4b_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_groups auth_user_groups_group_id_97559544_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_group_id_97559544_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_groups auth_user_groups_user_id_6a12ed8b_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_user_id_6a12ed8b_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_user_permissions auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_user_permissions auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: calendario_employee calendario_employee_user_id_0bc172a8_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_employee
    ADD CONSTRAINT calendario_employee_user_id_0bc172a8_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: calendario_permessirichiesta calendario_permessir_employee_id_c82059a0_fk_calendari; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_permessirichiesta
    ADD CONSTRAINT calendario_permessir_employee_id_c82059a0_fk_calendari FOREIGN KEY (employee_id) REFERENCES public.calendario_employee(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: calendario_saldoore calendario_saldoore_employee_id_23edd336_fk_calendari; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_saldoore
    ADD CONSTRAINT calendario_saldoore_employee_id_23edd336_fk_calendari FOREIGN KEY (employee_id) REFERENCES public.calendario_employee(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: calendario_smartworkingschedule calendario_smartwork_employee_id_4efbeb60_fk_calendari; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_smartworkingschedule
    ADD CONSTRAINT calendario_smartwork_employee_id_4efbeb60_fk_calendari FOREIGN KEY (employee_id) REFERENCES public.calendario_employee(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: calendario_smartworkingchange calendario_smartwork_employee_id_5299d17d_fk_calendari; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.calendario_smartworkingchange
    ADD CONSTRAINT calendario_smartwork_employee_id_5299d17d_fk_calendari FOREIGN KEY (employee_id) REFERENCES public.calendario_employee(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_content_type_id_c4bce8eb_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_content_type_id_c4bce8eb_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_user_id_c564eba6_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: ricca
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_user_id_c564eba6_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- PostgreSQL database dump complete
--

