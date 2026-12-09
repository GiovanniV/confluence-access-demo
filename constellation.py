"""Presentation-only access map. No credentials or test identities leave the app."""
NODES = {
    "console": ("01", "Flask console", "local", (-2.8, 1.55, 0), "I run the demo locally. Commands call Atlassian from Python; the browser only reads the resulting, sanitized status.", (("Control panel","/#run"),("Tenant verification code","/code/verify"))),
    "api": ("02", "Confluence REST", "local", (-0.9, 1.55, .35), "Before making a change, I verify the dedicated tenant and caller. Atlassian makes and enforces the access decisions.", (("Setup and identity checks","/#setup"),("REST client code","/code/rest"),("Tenant verification code","/code/verify"))),
    "people": ("03", "Five identities", "identity", (-2.8, .15, .5), "Giovanni is the site administrator. Avery, Morgan, Riley and Casey are the four standard demo users. The personas don’t rename the actual accounts.", (("Persona roster","/#users"),)),
    "group": ("04", "Standard-user group", "identity", (-.9, .15, -.35), "The custom group contains the four standard users, never the administrator. In this exercise the space permissions are assigned directly per user; group membership alone does not grant those permissions.", (("Group walkthrough","/#group"),("Membership code","/code/group"))),
    "OXCOLLAB": ("05", "Collaborative", "space", (1.12, .88, .45), "Avery administers this space. Morgan, Riley and Casey can read and write. Giovanni retains default administrator access.", (("Permission matrix","/#spaces"),("Space configuration code","/code/spaces"))),
    "OXRESTRICT": ("06", "Restricted", "space", (1.12, -.9, -.35), "Giovanni is the only space administrator. All four standard users can read, but cannot edit or comment.", (("Permission matrix","/#spaces"),("Space configuration code","/code/spaces"))),
    "page": ("07", "Design Review Brief", "proof", (3.0, .88, -.32), "The Collaborative page has an embedded synthetic diagram. Its direct reader list contains only Morgan. Being a space author does not grant access to this page.", (("Page and attachment code","/code/page"),("Proof runner","/proof"))),
    "proof": ("08", "Access proof", "proof", (3.0, -.9, .32), "Morgan sees the brief and image. Riley, who can work elsewhere in the same space, is denied on the identical URL. Avery demonstrates space administration separately.", (("Morgan","/proof#morgan"),("Riley","/proof#riley"),("Avery","/proof#avery"))),
}
EDGES = [
    ("console","api","REST requests","flow"),
    ("api","group","writes and checks membership","flow"),
    ("api","OXCOLLAB","configures workspace access","flow"),
    ("api","OXRESTRICT","configures workspace access","flow"),
    ("people","group","four standard users only","membership"),
    ("people","OXCOLLAB","direct user grants","permission"),
    ("people","OXRESTRICT","direct user grants","permission"),
    ("OXCOLLAB","page","contains restricted page","permission"),
    ("page","proof","same URL across separate sessions","proof"),
]
GUIDE = ("console","api","people","group","OXCOLLAB","OXRESTRICT","page","proof")


def model(navigation, repo):
    verified = navigation["links"]
    admin = {
        "api": ("Open Confluence Home","home"),
        "people": ("Open Users in Atlassian Admin","users"),
        "group": ("Open Groups in Atlassian Admin","groups"),
        "OXCOLLAB": ("Open Confluence Space Manager","manager"),
        "OXRESTRICT": ("Open Confluence Space Manager","manager"),
    }
    items = {}
    for key in GUIDE:
        order, label, layer, point, explanation, shortcuts = NODES[key]
        actions = [{"label":text,"url":url,"external":False} for text,url in shortcuts]
        if key in admin and verified.get(admin[key][1]):
            actions.append({"label":admin[key][0],"url":verified[admin[key][1]],"external":True})
        if key == "console" and repo.get("url"):
            actions.append({"label":"Open public source on GitHub","url":repo["url"],"external":True})
        items[key] = {"order":order,"label":label,"layer":layer,"point":point,
                      "explanation":explanation,"actions":actions}
    return {"nodes":items,"edges":EDGES,"guide":GUIDE}
